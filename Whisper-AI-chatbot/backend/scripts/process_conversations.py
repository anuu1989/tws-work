"""
Script to process banking conversations from TW Banking Samples.json
Sends conversations to the chat API in 4-turn chunks and stores responses.
"""
import json
import requests
import time
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any


# Configuration
API_URL = "http://localhost:8000/api/v1/chat"
INPUT_FILE = Path(__file__).parent.parent / "data" / "TW Banking Samples.json"
OUTPUT_DIR = Path(__file__).parent.parent / "data" / "processed_results"
MODEL_PROVIDER = "groq"  # Change to "anthropic" or "openai" as needed


def load_conversations(file_path: Path) -> List[Dict[str, Any]]:
    """Load conversations from JSON file"""
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def convert_role(role: str) -> str:
    """
    Convert role from dataset format to API format
    user -> customer
    assistant -> agent
    """
    role_mapping = {
        "user": "customer",
        "assistant": "agent"
    }
    return role_mapping.get(role, role)


def chunk_conversation(conversation: List[Dict[str, str]], chunk_size: int = 4) -> List[List[Dict[str, str]]]:
    """
    Split conversation into chunks of specified size

    Args:
        conversation: List of conversation messages
        chunk_size: Number of turns per chunk (default: 4)

    Returns:
        List of conversation chunks
    """
    chunks = []
    for i in range(0, len(conversation), chunk_size):
        chunk = conversation[i:i + chunk_size]
        chunks.append(chunk)
    return chunks


def send_to_api(conversation_chunk: List[Dict[str, str]], conversation_id: str, model_provider: str) -> Dict[str, Any]:
    """
    Send conversation chunk to the chat API

    Args:
        conversation_chunk: List of messages to send
        conversation_id: Unique conversation ID
        model_provider: LLM provider to use

    Returns:
        API response as dictionary
    """
    # Convert roles from dataset format to API format
    api_conversation = [
        {
            "role": convert_role(msg["role"]),
            "content": msg["content"]
        }
        for msg in conversation_chunk
    ]

    payload = {
        "conversation": api_conversation,
        "conversation_id": conversation_id,
        "model_provider": model_provider
    }

    try:
        response = requests.post(API_URL, json=payload, timeout=60)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error calling API: {e}")
        return {"error": str(e)}


def process_all_conversations(conversations: List[Dict[str, Any]], model_provider: str) -> List[Dict[str, Any]]:
    """
    Process all conversations from the dataset

    Args:
        conversations: List of conversation objects from JSON
        model_provider: LLM provider to use

    Returns:
        List of processed conversation results
    """
    results = []
    total_conversations = len(conversations)

    print(f"Processing {total_conversations} conversations...")
    print(f"Using model provider: {model_provider}")
    print(f"API URL: {API_URL}")
    print("-" * 80)

    for idx, conv_data in enumerate(conversations, 1):
        conv_id = conv_data["id"]
        conversation = conv_data["conversation"]

        print(f"\n[{idx}/{total_conversations}] Processing conversation {conv_id}")
        print(f"  Total turns: {len(conversation)}")

        # Split into 4-turn chunks
        chunks = chunk_conversation(conversation, chunk_size=4)
        print(f"  Number of chunks: {len(chunks)}")

        conversation_result = {
            "id": conv_id,
            "total_turns": len(conversation),
            "chunks": [],
            "traitmix_params": conv_data.get("traitmix_params", {}),
            "processed_at": datetime.now().isoformat()
        }

        # Process each chunk
        for chunk_idx, chunk in enumerate(chunks, 1):
            print(f"  Processing chunk {chunk_idx}/{len(chunks)} ({len(chunk)} turns)...")

            # Send to API
            api_response = send_to_api(chunk, conv_id, model_provider)

            chunk_result = {
                "chunk_number": chunk_idx,
                "chunk_size": len(chunk),
                "messages": chunk,
                "api_response": api_response
            }

            conversation_result["chunks"].append(chunk_result)

            # Show summary of API response
            if "error" not in api_response:
                print(f"    ✓ Success - Model: {api_response.get('model', 'N/A')}")
                if "keywords" in api_response:
                    print(f"      Keywords: {', '.join(api_response.get('keywords', []))[:80]}...")
                if "intent" in api_response:
                    print(f"      Intent: {api_response.get('intent', 'N/A')}")
                if "emotions" in api_response:
                    emotions = api_response.get('emotions', [])
                    if emotions:
                        emotion_str = ', '.join([f"{e['detected_emotion']}({e['intensity']})" for e in emotions[:3]])
                        print(f"      Emotions: {emotion_str}")
                if "recommended_actions" in api_response:
                    actions = api_response.get('recommended_actions', [])
                    if actions:
                        print(f"      Actions: {len(actions)} recommended")
            else:
                print(f"    ✗ Error: {api_response['error']}")

            # Small delay between chunks to avoid overwhelming the API
            if chunk_idx < len(chunks):
                time.sleep(0.5)

        results.append(conversation_result)

        # Save progress every 10 conversations
        if idx % 10 == 0:
            save_results(results, output_dir=OUTPUT_DIR, partial=True)
            print(f"\n  Progress saved ({idx}/{total_conversations} completed)")

    print(f"\n{'=' * 80}")
    print(f"Processing complete! Processed {total_conversations} conversations.")

    return results


def save_results(results: List[Dict[str, Any]], output_dir: Path, partial: bool = False):
    """
    Save processed results to JSON file

    Args:
        results: List of processed conversation results
        output_dir: Directory to save results
        partial: Whether this is a partial save (for progress tracking)
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    suffix = "_partial" if partial else ""
    output_file = output_dir / f"processed_conversations_{timestamp}{suffix}.json"

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    if not partial:
        print(f"\n✓ Results saved to: {output_file}")

    return output_file


def main():
    """Main execution function"""
    print("=" * 80)
    print("TW Banking Conversations Processor")
    print("=" * 80)

    # Load conversations
    print(f"\nLoading conversations from: {INPUT_FILE}")
    conversations = load_conversations(INPUT_FILE)
    print(f"✓ Loaded {len(conversations)} conversations")

    # Process all conversations
    results = process_all_conversations(conversations, MODEL_PROVIDER)

    # Save final results
    output_file = save_results(results, output_dir=OUTPUT_DIR, partial=False)

    # Print summary statistics
    print("\n" + "=" * 80)
    print("SUMMARY STATISTICS")
    print("=" * 80)

    total_chunks = sum(len(r["chunks"]) for r in results)
    successful_chunks = sum(
        1 for r in results
        for c in r["chunks"]
        if "error" not in c["api_response"]
    )

    print(f"Total conversations processed: {len(results)}")
    print(f"Total chunks processed: {total_chunks}")
    print(f"Successful API calls: {successful_chunks}/{total_chunks}")
    print(f"Success rate: {(successful_chunks/total_chunks*100):.1f}%")
    print(f"\nResults saved to: {output_file}")
    print("=" * 80)


if __name__ == "__main__":
    main()