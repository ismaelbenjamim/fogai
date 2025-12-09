"""
Script para processar áudios do Google Cloud PostgreSQL usando fogai.

Este script:
1. Conecta ao PostgreSQL do Google Cloud
2. Busca todos os registros de uma tabela específica
3. Processa cada áudio com o Anonymizer
4. Salva os resultados (opcionalmente de volta no banco)
"""

import os
import sys
import json
import time
from typing import List, Dict, Any, Optional
from pathlib import Path

# Adicionar o diretório raiz ao path
sys.path.insert(0, str(Path(__file__).parent))

# Carregar variáveis de ambiente do arquivo .env
try:
    from dotenv import load_dotenv
    
    # Tentar carregar .env do diretório atual (onde está o script)
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        load_dotenv(dotenv_path=env_path, override=True)
        print(f"✓ Arquivo .env carregado de: {env_path}")
    else:
        # Tentar carregar do diretório raiz do projeto
        root_env = Path(__file__).parent.parent / ".env"
        if root_env.exists():
            load_dotenv(dotenv_path=root_env, override=True)
            print(f"✓ Arquivo .env carregado de: {root_env}")
        else:
            # Tentar carregar do diretório de trabalho atual
            cwd_env = Path.cwd() / ".env"
            if cwd_env.exists():
                load_dotenv(dotenv_path=cwd_env, override=True)
                print(f"✓ Arquivo .env carregado de: {cwd_env}")
            else:
                print("⚠ Arquivo .env não encontrado nos seguintes locais:")
                print(f"  - {env_path}")
                print(f"  - {root_env}")
                print(f"  - {cwd_env}")
                print("  Usando apenas variáveis de ambiente do sistema.")
except ImportError:
    print("⚠ python-dotenv não instalado. Instale com: pip install python-dotenv")
    print("  Usando apenas variáveis de ambiente do sistema.")

from fogai import Anonymizer, FogaiConfig
import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2 import pool
import logging

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class CloudAudioProcessor:
    """Processador de áudios do Google Cloud PostgreSQL."""
    
    def __init__(
        self,
        db_config: Dict[str, Any],
        table_name: str,
        audio_column: str = "audio",
        id_column: str = "id",
        fogai_config: Optional[FogaiConfig] = None,
        test_connection: bool = True
    ):
        """Inicializa o processador.
        
        Args:
            db_config: Configuração do banco de dados PostgreSQL
                {
                    "host": "IP ou hostname",
                    "port": 5432,
                    "database": "nome_do_banco",
                    "user": "usuario",
                    "password": "senha",
                    "sslmode": "require"  # Para Google Cloud SQL
                }
            table_name: Nome da tabela a processar
            audio_column: Nome da coluna que contém o caminho/URL do áudio
            id_column: Nome da coluna de ID (para atualizar registros)
            fogai_config: Configuração do fogai (opcional)
            test_connection: Se True, testa a conexão na inicialização (padrão: True)
        """
        self.db_config = db_config
        self.table_name = table_name
        self.audio_column = audio_column
        self.id_column = id_column
        self.fogai_config = fogai_config or FogaiConfig(verbose=True)
        self.anonymizer = Anonymizer(config=self.fogai_config)
        
        # Testar conexão antes de criar pool (pode ser desabilitado com test_connection=False)
        # Se estiver usando Cloud SQL Proxy, pode desabilitar o teste inicial
        if test_connection:
            try:
                self._test_connection()
            except Exception as e:
                error_msg = str(e).lower()
                if "timeout" in error_msg or "timed out" in error_msg:
                    logger.error("\n" + "="*80)
                    logger.error("⚠️ ATENÇÃO: Conexão com timeout detectada!")
                    logger.error("="*80)
                    logger.error("Se você está usando Cloud SQL Proxy, certifique-se de que está rodando.")
                    logger.error("Se está usando IP direto, autorize seu IP no Google Cloud SQL.")
                    logger.error("\nPara pular o teste de conexão inicial, use:")
                    logger.error("  processor = CloudAudioProcessor(..., test_connection=False)")
                    logger.error("="*80)
                raise
        
        # Criar pool de conexões
        try:
            self.connection_pool = psycopg2.pool.ThreadedConnectionPool(
                minconn=1,
                maxconn=5,
                **db_config
            )
            logger.info("✓ Pool de conexões criado com sucesso")
        except Exception as e:
            logger.error(f"❌ Erro ao criar pool de conexões: {str(e)}")
            raise
    
    def _test_connection(self) -> bool:
        """Testa a conexão com o banco de dados e fornece diagnóstico detalhado.
        
        Returns:
            True se a conexão foi bem-sucedida, False caso contrário.
        """
        logger.info("="*80)
        logger.info("TESTANDO CONEXÃO COM O BANCO DE DADOS")
        logger.info("="*80)
        
        # Mostrar configuração (sem senha)
        logger.info(f"Host: {self.db_config['host']}")
        logger.info(f"Port: {self.db_config['port']}")
        logger.info(f"Database: {self.db_config['database']}")
        logger.info(f"User: {self.db_config['user']}")
        logger.info(f"SSL Mode: {self.db_config.get('sslmode', 'not set')}")
        
        try:
            logger.info("\nTentando conectar...")
            
            # Tentar conexão direta
            conn = psycopg2.connect(**self.db_config)
            cursor = conn.cursor()
            
            # Testar query simples
            cursor.execute("SELECT version();")
            version = cursor.fetchone()[0]
            logger.info(f"✓ Conexão estabelecida com sucesso!")
            logger.info(f"  Versão do PostgreSQL: {version[:50]}...")
            
            # Testar acesso à tabela
            cursor.execute(f"""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = '{self.table_name}'
                );
            """)
            table_exists = cursor.fetchone()[0]
            
            if table_exists:
                logger.info(f"✓ Tabela '{self.table_name}' encontrada")
                
                # Contar registros
                cursor.execute(f"SELECT COUNT(*) FROM {self.table_name};")
                count = cursor.fetchone()[0]
                logger.info(f"  Total de registros: {count}")
                
                # Verificar se a coluna de áudio existe
                cursor.execute(f"""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name = '{self.table_name}' 
                    AND column_name = '{self.audio_column}';
                """)
                if cursor.fetchone():
                    logger.info(f"✓ Coluna '{self.audio_column}' encontrada")
                else:
                    logger.warning(f"⚠ Coluna '{self.audio_column}' NÃO encontrada na tabela!")
                    logger.warning("  Verifique o nome da coluna na configuração AUDIO_COLUMN")
            else:
                logger.error(f"❌ Tabela '{self.table_name}' NÃO encontrada!")
                logger.error("  Verifique o nome da tabela na configuração TABLE_NAME")
            
            cursor.close()
            conn.close()
            
            logger.info("="*80)
            return True
            
        except psycopg2.OperationalError as e:
            logger.error("❌ Erro de conexão (OperationalError):")
            logger.error(f"  {str(e)}")
            logger.error("\n💡 POSSÍVEIS SOLUÇÕES:")
            
            error_str = str(e).lower()
            
            if "could not connect" in error_str or "connection refused" in error_str:
                logger.error("  1. Verifique se o IP está autorizado no Google Cloud SQL:")
                logger.error("     - Vá em Cloud SQL > Connections > Authorized networks")
                logger.error(f"     - Adicione seu IP atual: {self._get_public_ip()}")
                logger.error("  2. Se estiver usando Cloud SQL Proxy, verifique se está rodando")
                logger.error("  3. Verifique se a porta está correta (geralmente 5432)")
                
            elif "timeout" in error_str or "timed out" in error_str:
                logger.error("  1. ⚠️ TIMEOUT: A conexão está sendo bloqueada!")
                logger.error("     Isso geralmente significa que:")
                logger.error("     - Seu IP não está autorizado no Google Cloud SQL")
                logger.error("     - Há um firewall bloqueando a conexão")
                logger.error("     - O servidor não está aceitando conexões externas")
                logger.error("")
                logger.error("  2. 🔧 SOLUÇÃO IMEDIATA - Autorizar seu IP:")
                public_ip = self._get_public_ip()
                logger.error(f"     - Seu IP público: {public_ip}")
                logger.error("     - Vá em: Google Cloud Console > SQL > Seu Instance")
                logger.error("     - Clique em 'Connections' > 'Add network'")
                logger.error(f"     - Adicione: {public_ip}/32")
                logger.error("     - Aguarde 1-2 minutos e tente novamente")
                logger.error("")
                logger.error("  3. 🚀 SOLUÇÃO RECOMENDADA - Usar Cloud SQL Proxy:")
                logger.error("     - Mais seguro e não precisa autorizar IPs")
                logger.error("     - Execute: cloud_sql_proxy -instances=PROJECT:REGION:INSTANCE=tcp:5432")
                logger.error("     - Configure DB_HOST=localhost no .env")
                logger.error("     - Veja: README_CLOUD_PROCESSING.md para instruções completas")
                
            elif "password authentication failed" in error_str:
                logger.error("  1. Verifique o usuário e senha no arquivo .env")
                logger.error("  2. Verifique se o usuário existe no Cloud SQL")
                
            elif "database" in error_str and "does not exist" in error_str:
                logger.error("  1. Verifique o nome do banco de dados")
                logger.error("  2. Liste os bancos disponíveis no Cloud SQL")
                
            elif "ssl" in error_str or "certificate" in error_str:
                logger.error("  1. Para Google Cloud SQL, SSL é obrigatório")
                logger.error("  2. Tente usar sslmode='require' ou 'prefer'")
                logger.error("  3. Se usar Cloud SQL Proxy, pode usar sslmode='disable'")
            
            logger.error("\n📚 Para mais ajuda, consulte: README_CLOUD_PROCESSING.md")
            logger.error("="*80)
            raise
            
        except psycopg2.Error as e:
            logger.error(f"❌ Erro do PostgreSQL: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"❌ Erro inesperado: {str(e)}")
            raise
    
    def _get_public_ip(self) -> str:
        """Obtém o IP público atual (para ajudar na configuração do Cloud SQL)."""
        try:
            import urllib.request
            ip = urllib.request.urlopen('https://api.ipify.org').read().decode('utf8')
            return ip
        except:
            return "Não foi possível obter"
    
    def get_connection(self):
        """Obtém uma conexão do pool."""
        return self.connection_pool.getconn()
    
    def return_connection(self, conn):
        """Retorna uma conexão ao pool."""
        self.connection_pool.putconn(conn)
    
    def fetch_all_records(self) -> List[Dict[str, Any]]:
        """Busca todos os registros da tabela.
        
        Returns:
            Lista de dicionários com os registros.
        """
        conn = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            query = f"SELECT * FROM {self.table_name}"
            logger.info(f"Executando query: {query}")
            
            cursor.execute(query)
            records = cursor.fetchall()
            
            # Converter para lista de dicionários
            records_list = [dict(record) for record in records]
            
            logger.info(f"Encontrados {len(records_list)} registros")
            return records_list
            
        except Exception as e:
            logger.error(f"Erro ao buscar registros: {str(e)}")
            raise
        finally:
            if conn:
                self.return_connection(conn)
    
    def process_audio(self, audio_path: str, record_id: Optional[Any] = None) -> Dict[str, Any]:
        """Processa um único áudio.
        
        Args:
            audio_path: Caminho ou URL do arquivo de áudio
            record_id: ID do registro (para logging)
            
        Returns:
            Resultado do processamento do fogai.
        """
        try:
            if record_id:
                logger.info(f"Processando áudio {record_id}: {audio_path}")
            else:
                logger.info(f"Processando áudio: {audio_path}")
            
            # Verificar se o arquivo existe (se for caminho local)
            if not audio_path.startswith(('http://', 'https://', 'gs://')):
                if not os.path.exists(audio_path):
                    raise FileNotFoundError(f"Arquivo não encontrado: {audio_path}")
            
            # Processar com fogai
            result = self.anonymizer.anonymize_audio(audio_path)
            
            # Adicionar metadados
            result["audio_path"] = audio_path
            result["record_id"] = record_id
            result["processed_at"] = time.time()
            
            logger.info(
                f"✓ Áudio {record_id or audio_path} processado: "
                f"{len(result.get('entities_ner', []))} entidades NER, "
                f"{result.get('regex_pii_count', 0)} PIIs via regex"
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Erro ao processar áudio {record_id or audio_path}: {str(e)}")
            return {
                "error": str(e),
                "audio_path": audio_path,
                "record_id": record_id,
                "success": False
            }
    
    def save_result_to_db(
        self,
        record_id: Any,
        result: Dict[str, Any],
        result_column: str = "anonymization_result"
    ) -> bool:
        """Salva o resultado de volta no banco de dados.
        
        Args:
            record_id: ID do registro a atualizar
            result: Resultado do processamento
            result_column: Nome da coluna para salvar o resultado
            
        Returns:
            True se salvou com sucesso, False caso contrário.
        """
        conn = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Converter resultado para JSON
            result_json = json.dumps(result, ensure_ascii=False)
            
            # Atualizar registro
            query = f"""
                UPDATE {self.table_name}
                SET {result_column} = %s,
                    processed_at = NOW()
                WHERE {self.id_column} = %s
            """
            
            cursor.execute(query, (result_json, record_id))
            conn.commit()
            
            logger.info(f"✓ Resultado salvo no banco para registro {record_id}")
            return True
            
        except Exception as e:
            logger.error(f"Erro ao salvar resultado no banco: {str(e)}")
            if conn:
                conn.rollback()
            return False
        finally:
            if conn:
                self.return_connection(conn)
    
    def process_all(
        self,
        save_to_db: bool = False,
        result_column: str = "anonymization_result",
        output_file: Optional[str] = None,
        limit: Optional[int] = None,
        parallel: bool = True,
        max_workers: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Processa todos os áudios da tabela.
        
        Args:
            save_to_db: Se True, salva resultados de volta no banco
            result_column: Nome da coluna para salvar resultados
            output_file: Arquivo JSON para salvar resultados (opcional)
            limit: Limitar número de registros a processar (opcional)
            parallel: Se True, processa em paralelo (mais rápido)
            max_workers: Número máximo de workers paralelos (None = automático)
            
        Returns:
            Lista com todos os resultados.
        """
        logger.info("="*80)
        logger.info("INICIANDO PROCESSAMENTO EM LOTE")
        logger.info("="*80)
        
        # Buscar registros
        records = self.fetch_all_records()
        
        if limit:
            records = records[:limit]
            logger.info(f"Limitando processamento a {limit} registros")
        
        if not records:
            logger.warning("Nenhum registro encontrado!")
            return []
        
        # Preparar dados para processamento
        audio_data = []
        for record in records:
            record_id = record.get(self.id_column)
            audio_path = record.get(self.audio_column)
            
            if not audio_path:
                logger.warning(f"Registro {record_id} não tem campo {self.audio_column}")
                continue
            
            audio_data.append({
                "record_id": record_id,
                "audio_path": audio_path,
                "record": record
            })
        
        if not audio_data:
            logger.warning("Nenhum áudio válido encontrado!")
            return []
        
        total = len(audio_data)
        start_time = time.time()
        results = []
        
        # Processar em paralelo ou sequencial
        if parallel and total > 1:
            logger.info(f"Processando {total} áudios em PARALELO...")
            results = self._process_parallel(audio_data, save_to_db, result_column)
        else:
            logger.info(f"Processando {total} áudios SEQUENCIALMENTE...")
            results = self._process_sequential(audio_data, save_to_db, result_column)
        
        # Salvar em arquivo se solicitado
        if output_file:
            logger.info(f"Salvando resultados em {output_file}...")
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            logger.info(f"✓ Resultados salvos em {output_file}")
        
        # Estatísticas finais
        total_time = time.time() - start_time
        successful = sum(1 for r in results if r.get("success", True) and "error" not in r)
        failed = len(results) - successful
        
        logger.info("\n" + "="*80)
        logger.info("PROCESSAMENTO CONCLUÍDO")
        logger.info("="*80)
        logger.info(f"Total processado: {len(results)}")
        logger.info(f"Sucesso: {successful}")
        logger.info(f"Falhas: {failed}")
        logger.info(f"Tempo total: {total_time:.2f}s")
        if len(results) > 0:
            logger.info(f"Tempo médio por áudio: {total_time/len(results):.2f}s")
        
        return results
    
    def _process_sequential(
        self,
        audio_data: List[Dict[str, Any]],
        save_to_db: bool,
        result_column: str
    ) -> List[Dict[str, Any]]:
        """Processa áudios sequencialmente."""
        results = []
        total = len(audio_data)
        
        for idx, data in enumerate(audio_data, 1):
            record_id = data["record_id"]
            audio_path = data["audio_path"]
            record = data["record"]
            
            logger.info(f"\n[{idx}/{total}] Processando registro {record_id}...")
            
            # Processar áudio
            result = self.process_audio(audio_path, record_id)
            result["record"] = record
            
            # Salvar no banco se solicitado
            if save_to_db and record_id:
                self.save_result_to_db(record_id, result, result_column)
            
            results.append(result)
        
        return results
    
    def _process_parallel(
        self,
        audio_data: List[Dict[str, Any]],
        save_to_db: bool,
        result_column: str,
        max_workers: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Processa áudios em paralelo usando fogai batch processing."""
        # Extrair apenas os caminhos dos áudios
        audio_paths = [data["audio_path"] for data in audio_data]
        
        # Criar mapeamento de caminho para dados do registro
        path_to_data = {data["audio_path"]: data for data in audio_data}
        
        # Processar em batch usando fogai (já otimizado para paralelo)
        results = []
        processed_count = 0
        total = len(audio_paths)
        
        logger.info(f"Iniciando processamento paralelo de {total} áudios...")
        
        for audio_path, result in self.anonymizer.anonymize_audio_batch(audio_paths, max_workers=max_workers):
            processed_count += 1
            data = path_to_data.get(audio_path, {})
            record_id = data.get("record_id")
            record = data.get("record", {})
            
            # Adicionar metadados do registro
            result["record_id"] = record_id
            result["record"] = record
            
            # Salvar no banco se solicitado
            if save_to_db and record_id:
                self.save_result_to_db(record_id, result, result_column)
            
            results.append(result)
            
            # Log de progresso
            logger.info(
                f"Progresso: {processed_count}/{total} ({processed_count/total*100:.1f}%) | "
                f"Registro {record_id} processado"
            )
        
        return results
    
    def close(self):
        """Fecha o pool de conexões."""
        if self.connection_pool:
            self.connection_pool.closeall()
            logger.info("Pool de conexões fechado")


def main():
    """Função principal."""
    
    # ==========================================
    # CONFIGURAÇÃO DO BANCO DE DADOS
    # ==========================================
    # IMPORTANTE: Configure estas variáveis com suas credenciais
    # Para Google Cloud SQL, você pode usar:
    # - Cloud SQL Proxy (recomendado)
    # - IP público com SSL
    # - Private IP (se estiver na mesma VPC)
    
    DB_CONFIG = {
        "host": os.getenv("DB_HOST", "localhost"),  # IP do Cloud SQL ou localhost se usar proxy
        "port": int(os.getenv("DB_PORT", "5432")),
        "database": os.getenv("DB_NAME", "seu_banco"),
        "user": os.getenv("DB_USER", "seu_usuario"),
        "password": os.getenv("DB_PASSWORD", "sua_senha"),
        "sslmode": os.getenv("DB_SSLMODE", "require"),  # require, prefer, disable
    }
    
    # Validar configuração
    if DB_CONFIG["host"] == "localhost" and DB_CONFIG["database"] == "seu_banco":
        logger.error(
            "❌ Configuração padrão detectada! "
            "Configure as variáveis de ambiente no arquivo .env ou edite o script."
        )
        logger.error("Variáveis necessárias: DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD")
        sys.exit(1)
    
    # Log da configuração (sem senha)
    logger.info(f"Configuração do banco carregada:")
    logger.info(f"  Host: {DB_CONFIG['host']}")
    logger.info(f"  Port: {DB_CONFIG['port']}")
    logger.info(f"  Database: {DB_CONFIG['database']}")
    logger.info(f"  User: {DB_CONFIG['user']}")
    logger.info(f"  SSL Mode: {DB_CONFIG['sslmode']}")

    # ==========================================
    # CONFIGURAÇÃO DA TABELA
    # ==========================================
    TABLE_NAME = os.getenv("TABLE_NAME", "sua_tabela")
    AUDIO_COLUMN = os.getenv("AUDIO_COLUMN", "audio")  # Nome da coluna com caminho do áudio
    ID_COLUMN = os.getenv("ID_COLUMN", "id")  # Nome da coluna de ID
    
    # ==========================================
    # CONFIGURAÇÃO DO FOGAI
    # ==========================================
    fogai_config = FogaiConfig(
        verbose=True,
        enable_rewrite=False,  # Desabilitar rewrite para processamento em lote
    )
    
    # ==========================================
    # PROCESSAR
    # ==========================================
    processor = None
    try:
        processor = CloudAudioProcessor(
            db_config=DB_CONFIG,
            table_name=TABLE_NAME,
            audio_column=AUDIO_COLUMN,
            id_column=ID_COLUMN,
            fogai_config=fogai_config
        )
        
        # Processar todos os áudios
        results = processor.process_all(
            save_to_db=True,  # Salvar resultados de volta no banco
            result_column="anonymization_result",  # Nome da coluna para salvar
            output_file="results.json",  # Salvar também em arquivo JSON
            limit=None,  # Processar todos (ou defina um número para testar)
            parallel=True,  # Processar em paralelo (mais rápido)
            max_workers=None  # Automático (ou defina número de workers)
        )
        
        logger.info(f"\n✓ Processamento concluído! {len(results)} áudios processados.")
        
    except Exception as e:
        logger.error(f"Erro fatal: {str(e)}", exc_info=True)
        sys.exit(1)
    finally:
        if processor:
            processor.close()


if __name__ == "__main__":
    main()

