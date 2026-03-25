from ingestion.importer import import_all
from storage.db import init_db, insert_message, get_all_clients, log_pipeline_run, create_client, get_client_by_id
from collections import defaultdict
from datetime import datetime
from pipeline.summarizer_with_ai import build_client_pulse
from storage.db import save_pulse
from pathlib import Path
from config import USE_REAL_LLM

# Default client configurations for sandbox data
DEFAULT_CLIENTS = {
    "AcmeCorp": {"name": "Acme Corp", "owner": "Sarah Chen", "tier": "Enterprise", "keywords": ["acme", "acmecorp"]},
    "BetaInc": {"name": "Beta Inc", "owner": "James Park", "tier": "Growth", "keywords": ["beta"]},
    "GammaTech": {"name": "Gamma Tech", "owner": "Maria Santos", "tier": "Enterprise", "keywords": ["gamma", "gammatech"]},
}

def ensure_clients_exist(client_ids: set):
    """Ensure all clients have proper metadata"""
    for client_id in client_ids:
        existing = get_client_by_id(client_id)
        if not existing:
            # Create new client with default metadata
            config = DEFAULT_CLIENTS.get(client_id, {})
            create_client(
                name=config.get("name", client_id),
                owner=config.get("owner", "Unassigned"),
                tier=config.get("tier", "Growth"),
                keywords=config.get("keywords", [])
            )
            print(f"Created client: {client_id}")

def run_poll():
    print("Starting Pipeline Poll...\n")
    init_db()

    error_message = None

    try:
        # 1. Ingestion + Dedup
        messages = import_all()
        print(f"Import {len(messages)} messages (deduplicated and processed)\n")

        new_count = 0
        updated_clients = set()

        for msg in messages:
            if insert_message(msg):
                new_count += 1
                updated_clients.add(msg.client_id)

        print(f"This time, {new_count} new messages have been added")
        print(f"Affected customers: {list(updated_clients)}")

        # Ensure all clients exist with proper metadata
        ensure_clients_exist(updated_clients)

        # 2. Generate a ClientPulse for each affected client
        # If using real LLM, also regenerate pulses for existing clients
        clients_to_update = list(updated_clients)
        if USE_REAL_LLM:
            # Also update all existing clients when using real LLM
            all_clients = get_all_clients()
            clients_to_update = [c["id"] for c in all_clients]
            print(f"Using real LLM, will update all clients: {clients_to_update}")

        print("\nBegin to generate ClientPulse...\n")
        for client_id in clients_to_update:
            pulse = build_client_pulse(client_id)
            if pulse:
                save_pulse(pulse)

                # export JSON (Easy to debug)
                Path("data").mkdir(exist_ok=True)
                with open(f"data/pulse_{client_id}.json", "w", encoding="utf-8") as f:
                    f.write(pulse.model_dump_json(indent=2))
                print(f"   -> {client_id} Pulse generated and saved")

        # 3. Display the current status of all customers
        print("\n📋 All current customers & last update:")
        all_clients = get_all_clients()
        for client in all_clients:
            print(f"   • {client['name']} ({client['id']})  → Last contact: {client.get('lastContact', 'N/A')}")

        print("\n🎉 Poll completed!")

        # Log successful run
        log_pipeline_run(
            status="success",
            messages_processed=new_count,
            clients_updated=list(updated_clients),
            error_message=None
        )

        return updated_clients

    except Exception as e:
        error_message = str(e)
        print(f"❌ Pipeline error: {error_message}")

        # Log failed run
        log_pipeline_run(
            status="failed",
            messages_processed=0,
            clients_updated=[],
            error_message=error_message
        )

        raise

if __name__ == "__main__":
    run_poll()