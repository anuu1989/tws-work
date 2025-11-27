"""
Setup verification script for evaluation framework
"""
import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent))


def check_api_keys():
    """Check if API keys are configured"""
    print("Checking API keys...")

    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent.parent / '.env')

    keys_status = {}
    required_keys = ['ANTHROPIC_API_KEY', 'OPENAI_API_KEY', 'GROQ_API_KEY']

    for key in required_keys:
        value = os.getenv(key)
        is_set = value and value != f'your_{key.lower()}_here'
        keys_status[key] = is_set

        status = "✓" if is_set else "✗"
        print(f"  {status} {key}: {'Set' if is_set else 'Not set or placeholder'}")

    return all(keys_status.values())


def check_dependencies():
    """Check if required packages are installed"""
    print("\nChecking dependencies...")

    dependencies = {
        'numpy': 'numpy',
        'anthropic': 'anthropic',
        'openai': 'openai',
        'groq': 'groq',
        'python-dotenv': 'dotenv',
    }

    all_installed = True

    for package_name, import_name in dependencies.items():
        try:
            __import__(import_name)
            print(f"  ✓ {package_name}")
        except ImportError:
            print(f"  ✗ {package_name} - Run: pip install {package_name}")
            all_installed = False

    return all_installed


def check_dataset():
    """Check if dataset exists"""
    print("\nChecking dataset...")

    dataset_path = Path(__file__).parent.parent / 'tests' / 'TW Financial Hardship Batch.json'

    if dataset_path.exists():
        print(f"  ✓ Dataset found at: {dataset_path}")

        # Check size
        import json
        with open(dataset_path, 'r') as f:
            data = json.load(f)
            print(f"  ✓ {len(data)} conversations loaded")
        return True
    else:
        print(f"  ✗ Dataset not found at: {dataset_path}")
        return False


def check_model_clients():
    """Check if model clients can be initialized"""
    print("\nTesting model client initialization...")

    try:
        from utils.model_clients import create_clients
        clients = create_clients()
        print(f"  ✓ {len(clients)} client(s) initialized: {list(clients.keys())}")
        return len(clients) > 0
    except Exception as e:
        print(f"  ✗ Failed to initialize clients: {e}")
        return False


def check_file_structure():
    """Check if all required files exist"""
    print("\nChecking file structure...")

    required_files = [
        'utils/dataset_loader.py',
        'utils/model_clients.py',
        'prompts/keyword_extraction_prompt.py',
        'baseline/run_evaluation.py',
        'baseline/metrics_calculator.py',
        'README.md',
        'requirements.txt',
    ]

    base_path = Path(__file__).parent
    all_exist = True

    for file_path in required_files:
        full_path = base_path / file_path
        exists = full_path.exists()
        status = "✓" if exists else "✗"
        print(f"  {status} {file_path}")

        if not exists:
            all_exist = False

    return all_exist


def main():
    """Run all checks"""
    print("="*60)
    print("EVALUATION FRAMEWORK SETUP VERIFICATION")
    print("="*60)

    checks = {
        'File Structure': check_file_structure(),
        'Dependencies': check_dependencies(),
        'Dataset': check_dataset(),
        'API Keys': check_api_keys(),
        'Model Clients': check_model_clients(),
    }

    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)

    all_passed = True
    for check_name, passed in checks.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"  {status}: {check_name}")
        if not passed:
            all_passed = False

    print("="*60)

    if all_passed:
        print("\n🎉 All checks passed! You're ready to run evaluations.")
        print("\nNext step:")
        print("  python baseline/run_evaluation.py --num-conversations 20 --phase phase1")
    else:
        print("\n⚠️  Some checks failed. Please fix the issues above.")

        if not checks['Dependencies']:
            print("\nTo install dependencies:")
            print("  pip install -r evaluation/requirements.txt")

        if not checks['API Keys']:
            print("\nTo configure API keys:")
            print("  Edit backend/.env and add your API keys")

    print()


if __name__ == "__main__":
    main()
