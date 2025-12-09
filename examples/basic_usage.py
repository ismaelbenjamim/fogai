"""
Basic usage examples for fogai framework.

This file demonstrates the main features of the fogai framework.
"""

import json
from fogai import Anonymizer, FogaiConfig, NERModel, ASRModel, Masker


def example_basic_anonymization():
    """Example 1: Basic text anonymization."""
    print("\n" + "="*60)
    print("EXAMPLE 1: Basic Text Anonymization")
    print("="*60)
    
    # Create anonymizer with default config
    anonymizer = Anonymizer()
    
    # Anonymize text
    text = (
        "Meu nome é João Silva, moro na Rua das Flores, 123, em Curitiba. "
        "Meu CPF é 123.456.789-10 e meu email é joao@example.com."
    )
    
    result = anonymizer.anonymize(text)
    print("\nOriginal:", text)
    print("\nMasked:", result["masked"])
    print("\nDetected entities:", result["entities_ner"])
    print("\nTotal PII count:", result["pii_count_total"])
    print("\nProcessing time:", f"{result['processing_time']:.3f}s")


def example_custom_config():
    """Example 2: Using custom configuration."""
    print("\n" + "="*60)
    print("EXAMPLE 2: Custom Configuration")
    print("="*60)
    
    # Create custom configuration
    config = FogaiConfig(
        verbose=True,
        log_level="DEBUG",
        custom_patterns={
            "CUSTOM_ID": r"\bID-\d{6}\b"  # Custom pattern
        }
    )
    
    anonymizer = Anonymizer(config=config)
    
    text = "Meu ID é ID-123456 e meu CPF é 123.456.789-10."
    result = anonymizer.anonymize(text)
    
    print("\nResult:", json.dumps(result, indent=2, ensure_ascii=False))


def example_audio_anonymization():
    """Example 3: Audio transcription and anonymization."""
    print("\n" + "="*60)
    print("EXAMPLE 3: Audio Anonymization")
    print("="*60)
    
    anonymizer = Anonymizer()
    
    # Anonymize audio file
    audio_path = "audios/19_06-_Jaquiely_-_Esquizofrenia.m4a"
    
    try:
        result = anonymizer.anonymize_audio(audio_path)
        print("\nTranscribed text:", result["original"])
        print("\nAnonymized text:", result["masked"])
    except FileNotFoundError:
        print(f"\nAudio file not found: {audio_path}")
        print("Please provide a valid audio file path.")


def example_individual_components():
    """Example 4: Using individual components."""
    print("\n" + "="*60)
    print("EXAMPLE 4: Using Individual Components")
    print("="*60)
    
    config = FogaiConfig()
    
    # Use NER model directly
    print("\n--- Using NER Model ---")
    ner_model = NERModel(config=config)
    entities = ner_model.predict("João Silva mora em São Paulo.")
    print("Detected entities:", entities)
    
    # Use Masker directly
    print("\n--- Using Masker ---")
    masker = Masker(config=config)
    result = masker.process("João Silva, CPF: 123.456.789-10")
    print("Masked text:", result["masked_text"])
    print("NER entities:", result["ner_entities"])
    print("Regex PII count:", result["regex_pii_count"])


def example_batch_processing():
    """Example 5: Batch processing multiple texts."""
    print("\n" + "="*60)
    print("EXAMPLE 5: Batch Processing")
    print("="*60)
    
    anonymizer = Anonymizer()
    
    texts = [
        "João Silva, CPF 123.456.789-10, email joao@example.com",
        "Maria Santos mora na Rua das Flores, 123",
        "Pedro Costa, telefone 11987654321"
    ]
    
    results = []
    for i, text in enumerate(texts, 1):
        print(f"\nProcessing text {i}/{len(texts)}...")
        result = anonymizer.anonymize(text)
        results.append(result)
        print(f"  Masked: {result['masked']}")
        print(f"  PII count: {result['pii_count_total']}")
    
    print(f"\nTotal texts processed: {len(results)}")


if __name__ == "__main__":
    # Run examples
    example_basic_anonymization()
    example_custom_config()
    # example_audio_anonymization()  # Uncomment if audio file exists
    example_individual_components()
    example_batch_processing()
    
    print("\n" + "="*60)
    print("All examples completed!")
    print("="*60)

