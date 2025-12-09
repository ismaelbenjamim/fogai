"""
Main entry point for fogai framework examples and testing.

This file demonstrates how to use the fogai framework API.
"""

import json
import torch
import numpy as np
from fogai import Anonymizer, FogaiConfig


def make_json_serializable(obj):
    """Convert numpy/PyTorch types to native Python types for JSON serialization.
    
    Args:
        obj: Object that may contain non-JSON-serializable types.
        
    Returns:
        Object with all values converted to JSON-serializable types.
    """
    if isinstance(obj, dict):
        return {key: make_json_serializable(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [make_json_serializable(item) for item in obj]
    elif isinstance(obj, (np.integer, np.floating)):
        return obj.item()
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif hasattr(obj, 'item'):  # PyTorch tensors, numpy scalars
        return obj.item()
    elif isinstance(obj, (np.float32, np.float64)):
        return float(obj)
    elif isinstance(obj, (np.int32, np.int64)):
        return int(obj)
    else:
        return obj

# Check CUDA availability
print("Torch CUDA:", torch.cuda.is_available())

# ==========================================
# CONFIGURATION
# ==========================================

# Create custom configuration (optional)
config = FogaiConfig(
    verbose=True,
    enable_rewrite=False,  # Set to True to enable LLM rewriting
)

# ==========================================
# INITIALIZE ANONYMIZER
# ==========================================

# Initialize the anonymizer with configuration
anonymizer = Anonymizer(config=config)

# ==========================================
# EXAMPLES
# ==========================================

if __name__ == "__main__":
    # Example 1: Anonymize text
    # print("\n===== EXEMPLO 1: ANONIMIZAÇÃO DE TEXTO =====")
    # texto = (
    #     "Meu nome é João Silva, moro na Rua das Flores, 123, em Curitiba desde 2015. "
    #     "Meu CPF é 123.456.789-10 e meu CNPJ é 22.333.444/0001-55. "
    #     "Meu email é joao.silva@example.com e meu telefone é 11987654321."
    # )
    
    # result = anonymizer.anonymize(texto)
    # print(json.dumps(result, indent=2, ensure_asclscii=False))
    
    # Example 2: Anonymize audio (uncomment to use)
    # print("\n===== EXEMPLO 2: ANONIMIZAÇÃO DE ÁUDIO =====")
    # audio_result = anonymizer.anonymize_audio("audios/19_06-_Jaquiely_-_Esquizofrenia.m4a")
    # print(json.dumps(audio_result, indent=2, ensure_ascii=False))
    
    # Example 3: Anonymize multiple audios in parallel
    print("\n===== EXEMPLO 3: ANONIMIZAÇÃO PARALELA DE MÚLTIPLOS ÁUDIOS =====")
    audio_paths = [
        "audios/19_06-_Jaquiely_-_Esquizofrenia.m4a",
        #"audios/04_04_25-_Bernardete_de_Lourdes_M_Barbosa_de_Jesus_-_Controle_TAGTPTDM-_D_qEjJJ8f.m4a",
        #"audios/04_04_25-_Maria_Rita_Mesquita_Barbosa_de_Jesus_-_21700562_-_Controle_Tran_PPYb7XA.m4a",
    ]
    
    print(f"Processando {len(audio_paths)} áudios em paralelo...")
    print("Resultados serão exibidos assim que cada áudio for processado:\n")
    
    for audio_path, result in anonymizer.anonymize_audio_batch(audio_paths):
        print(f"\n{'='*80}")
        print(f"✓ Processado: {audio_path}")
        print(f"{'='*80}")
        
        if "error" in result:
            print(f"  ❌ Erro: {result['error']}")
        else:
            # Informações de tempo
            print(f"\n⏱️  TEMPOS DE PROCESSAMENTO:")
            print(f"  • Tempo total: {result['metadata']['total_time']:.2f}s")
            if 'transcription_time' in result['metadata']:
                print(f"  • Transcrição: {result['metadata']['transcription_time']:.2f}s")
            if 'anonymization_time' in result['metadata']:
                print(f"  • Anonimização: {result['metadata']['anonymization_time']:.2f}s")
            if result['metadata'].get('rewrite_time'):
                print(f"  • Rewrite: {result['metadata']['rewrite_time']:.2f}s")
            
            # Texto original
            print(f"\n📝 TEXTO ORIGINAL (Transcrição):")
            original_text = result.get('original', '')
            if len(original_text) > 200:
                print(f"  {original_text[:200]}...")
            else:
                print(f"  {original_text}")
            
            # Texto mascarado
            print(f"\n🔒 TEXTO MASCARADO:")
            masked_text = result.get('masked', '')
            if len(masked_text) > 200:
                print(f"  {masked_text[:200]}...")
            else:
                print(f"  {masked_text}")
            
            # Texto final (se houver rewrite)
            if result.get('final'):
                print(f"\n✨ TEXTO FINAL (Reescrito):")
                final_text = result['final']
                if len(final_text) > 200:
                    print(f"  {final_text[:200]}...")
                else:
                    print(f"  {final_text}")
            
            # Estatísticas de PII
            print(f"\n🔍 DETECÇÃO DE PII:")
            print(f"  • Total de PIIs: {result.get('pii_count_total', 0)}")
            print(f"  • Via NER: {len(result.get('entities_ner', []))}")
            print(f"  • Via Regex: {result.get('regex_pii_count', 0)}")
            
            # Entidades NER detectadas
            if result.get('entities_ner'):
                print(f"\n🏷️  ENTIDADES NER DETECTADAS:")
                for entity in result['entities_ner']:
                    # Handle both dict and string formats (backward compatibility)
                    if isinstance(entity, dict):
                        entity_label = entity.get('entity', entity.get('entity_group', 'N/A'))
                        entity_word = entity.get('word', 'N/A')
                        entity_str = f"  • {entity_label}: '{entity_word}'"
                        if 'score' in entity:
                            entity_str += f" (confiança: {entity['score']:.2f})"
                    else:
                        # Fallback for string format
                        entity_str = f"  • {entity}"
                    print(entity_str)
            
            # Metadados
            print(f"\n⚙️  METADADOS:")
            metadata = result.get('metadata', {})
            print(f"  • Rewrite habilitado: {metadata.get('rewrite_enabled', False)}")
            if 'config' in metadata:
                config_info = metadata['config']
                print(f"  • Modelo NER: {config_info.get('ner_model', 'N/A')}")
                print(f"  • Modelo ASR: {config_info.get('asr_model', 'N/A')}")
            
            # Objeto completo em JSON (para debug completo)
            print(f"\n📋 OBJETO COMPLETO (JSON):")
            # Convert to JSON-serializable format
            serializable_result = make_json_serializable(result)
            print(json.dumps(serializable_result, indent=2, ensure_ascii=False))
