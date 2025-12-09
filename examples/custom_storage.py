"""
Example: Custom storage implementation for fogai results.

This example shows how to implement custom storage for anonymization results,
demonstrating that the framework returns all necessary data for observability.
"""

import json
from datetime import datetime
from fogai import Anonymizer, FogaiConfig

# Note: The framework doesn't include storage implementations.
# You implement your own storage using the returned data.


def example_custom_storage():
    """Example 1: Save to custom storage (e.g., JSON file)."""
    print("\n" + "="*60)
    print("EXAMPLE 1: Custom Storage (JSON)")
    print("="*60)
    
    anonymizer = Anonymizer()
    
    text = "Meu nome é João Silva, CPF 123.456.789-10, email joao@example.com"
    result = anonymizer.anonymize(text)
    
    # Custom storage implementation
    storage_data = {
        "timestamp": datetime.now().isoformat(),
        "original": result["original"],
        "masked": result["masked"],
        "final": result["final"],
        "entities_ner": result["entities_ner"],
        "regex_pii_count": result["regex_pii_count"],
        "pii_count_total": result["pii_count_total"],
        "processing_time": result["processing_time"],
        "metadata": result["metadata"]
    }
    
    # Save to JSON file
    with open("anonymization_results.json", "a", encoding="utf-8") as f:
        f.write(json.dumps(storage_data, ensure_ascii=False) + "\n")
    
    print("Result saved to anonymization_results.json")
    print(f"Total PII detected: {result['pii_count_total']}")
    print(f"Processing time: {result['processing_time']:.3f}s")


def example_sqlite_storage():
    """Example 2: Custom SQLite storage implementation."""
    print("\n" + "="*60)
    print("EXAMPLE 2: Custom SQLite Storage")
    print("="*60)
    
    import sqlite3
    import json
    from datetime import datetime
    
    anonymizer = Anonymizer()
    
    text = "Maria Santos, CPF 987.654.321-00"
    result = anonymizer.anonymize(text)
    
    # Implement your own SQLite storage
    conn = sqlite3.connect("custom_anonymization.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS anonymized_texts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            original TEXT,
            masked TEXT,
            final TEXT,
            entities_detected TEXT,
            pii_count INTEGER,
            processing_time REAL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    cursor.execute("""
        INSERT INTO anonymized_texts 
        (original, masked, final, entities_detected, pii_count, processing_time)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        result["original"],
        result["masked"],
        result["final"],
        json.dumps(result["entities_ner"]),
        result["pii_count_total"],
        result["processing_time"]
    ))
    conn.commit()
    conn.close()
    
    print("Result saved to custom SQLite database")


def example_observability_data():
    """Example 3: Using returned data for observability/monitoring."""
    print("\n" + "="*60)
    print("EXAMPLE 3: Observability Data")
    print("="*60)
    
    anonymizer = Anonymizer()
    
    text = "João Silva mora na Rua das Flores, 123"
    result = anonymizer.anonymize(text)
    
    # All data needed for observability is in the result
    print("\nComplete result structure:")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    
    print("\n--- Observability Metrics ---")
    print(f"Processing Time: {result['processing_time']:.3f}s")
    print(f"Total PII Detected: {result['pii_count_total']}")
    print(f"NER Entities: {len(result['entities_ner'])}")
    print(f"Regex PII: {result['regex_pii_count']}")
    print(f"Rewrite Enabled: {result['metadata']['rewrite_enabled']}")
    print(f"NER Model: {result['metadata']['config']['ner_model']}")
    
    # You can send this to your monitoring system
    # e.g., Prometheus, DataDog, CloudWatch, etc.
    metrics = {
        "processing_time_seconds": result["processing_time"],
        "pii_count": result["pii_count_total"],
        "ner_entities_count": len(result["entities_ner"]),
        "regex_pii_count": result["regex_pii_count"]
    }
    
    print("\nMetrics for monitoring:")
    print(json.dumps(metrics, indent=2))


def example_batch_with_storage():
    """Example 4: Batch processing with custom storage."""
    print("\n" + "="*60)
    print("EXAMPLE 4: Batch Processing with Storage")
    print("="*60)
    
    anonymizer = Anonymizer()
    
    texts = [
        "João Silva, CPF 123.456.789-10",
        "Maria Santos, email maria@example.com",
        "Pedro Costa, telefone 11987654321"
    ]
    
    results = []
    for text in texts:
        result = anonymizer.anonymize(text)
        results.append(result)
    
    # Custom batch storage
    batch_data = {
        "batch_id": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "total_items": len(results),
        "total_pii": sum(r["pii_count_total"] for r in results),
        "avg_processing_time": sum(r["processing_time"] for r in results) / len(results),
        "results": results
    }
    
    with open(f"batch_{batch_data['batch_id']}.json", "w", encoding="utf-8") as f:
        json.dump(batch_data, f, indent=2, ensure_ascii=False)
    
    print(f"Batch processed: {len(results)} items")
    print(f"Total PII detected: {batch_data['total_pii']}")
    print(f"Average processing time: {batch_data['avg_processing_time']:.3f}s")


if __name__ == "__main__":
    example_custom_storage()
    example_sqlite_storage()
    example_observability_data()
    example_batch_with_storage()
    
    print("\n" + "="*60)
    print("All examples completed!")
    print("="*60)
    print("\nNote: The framework returns all data needed for storage.")
    print("You decide how and where to persist it.")

