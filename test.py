from fogai import Anonymizer, FogaiConfig


# Teste 2: Modelo Large
config2 = FogaiConfig(
    ner_model_name="marquesafonso/bertimbau-large-ner-selective"
)

anonymizer2 = Anonymizer(config=config2)

text = "Jaquiele foi atendida por Luiz Pernambucano. Jaquiele é uma mulher de 20 anos. Ela tem o cpf 192.421.512-26 e o cnpj 22.333.444/0001-55. Ela trabalha na Stefanini e sua amigas são Jeniffer e Andrezza que moram perto do Curado I, na rua das flores, 123, em Curitiba."

result2 = anonymizer2.anonymize(text)

print(f"Modelo 2: {len(result2['entities_ner'])} entidades")