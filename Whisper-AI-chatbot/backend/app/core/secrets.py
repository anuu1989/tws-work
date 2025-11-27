import os
import json
import logging
from typing import Optional
import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


def get_secret_from_aws(secret_name: str, region: str = "ap-southeast-2") -> Optional[str]:
    """
    Retrieve a secret value from AWS Secrets Manager.

    Args:
        secret_name: The name or ARN of the secret in AWS Secrets Manager
        region: AWS region where the secret is stored (default: ap-southeast-2)

    Returns:
        The secret value as a string, or None if retrieval fails
    """
    try:

        # Create a Secrets Manager client
        session = boto3.session.Session()
        client = session.client(
            service_name='secretsmanager',
            region_name=region
        )

        try:
            get_secret_value_response = client.get_secret_value(
                SecretId=secret_name
            )
        except ClientError as e:
            logger.error(f"Failed to retrieve secret '{secret_name}': {e}")
            return None

        # Secrets Manager can store secrets as either string or binary
        if 'SecretString' in get_secret_value_response:
            secret = get_secret_value_response['SecretString']

            # Try to parse as JSON in case it's a key-value pair
            try:
                secret_dict = json.loads(secret)
                if isinstance(secret_dict, dict):
                    # If it's a dict with a single key, return that value
                    if len(secret_dict) == 1:
                        return list(secret_dict.values())[0]
                    # If it's a dict with multiple keys, look for common key names
                    for key in ['api_key', 'key', 'token', 'value']:
                        if key in secret_dict:
                            return secret_dict[key]
                    # If no common keys found, return the first value
                    return list(secret_dict.values())[0]
                else:
                    # JSON but not a dict (array, string, etc.)
                    return str(secret_dict)
            except json.JSONDecodeError:
                # It's a plain string secret (most common for API keys)
                return secret.strip()
        else:
            # Binary secret (unlikely for API keys)
            logger.warning(f"Secret '{secret_name}' is binary, expected string")
            return None

    except ImportError:
        logger.warning("boto3 not installed - cannot retrieve secrets from AWS Secrets Manager")
        return None
    except Exception as e:
        logger.error(f"Unexpected error retrieving secret '{secret_name}': {e}")
        return None


def get_api_key(env_var_name: str, secret_name: Optional[str] = None, aws_region: str = "ap-southeast-2") -> str:
    """
    Get an API key from environment variable or AWS Secrets Manager.

    Priority:
    1. Environment variable (for local development with .env)
    2. AWS Secrets Manager (for ECS Fargate deployment)

    Args:
        env_var_name: Name of the environment variable to check first
        secret_name: Optional AWS Secrets Manager secret name.
                    If None, uses env_var_name as the secret name.
        aws_region: AWS region for Secrets Manager (default: ap-southeast-2)

    Returns:
        The API key value, or empty string if not found
    """
    # First, try to get from environment variable (local .env or explicitly set)
    api_key = os.getenv(env_var_name, "").strip()

    if api_key:
        logger.info(f"Using {env_var_name} from environment variable")
        return api_key

    # If not in environment, try AWS Secrets Manager
    # Check multiple indicators for AWS environment
    is_aws_environment = (
        os.getenv('ECS_CONTAINER_METADATA_URI_V4') is not None or  # ECS Fargate
        os.getenv('ECS_CONTAINER_METADATA_URI') is not None or     # ECS EC2
        os.getenv('AWS_EXECUTION_ENV') is not None or              # Lambda/ECS
        os.getenv('AWS_REGION') is not None                        # General AWS env
    )

    if is_aws_environment or secret_name:  # Always try if explicit secret_name provided
        logger.info(f"{env_var_name} not in environment, attempting to fetch from AWS Secrets Manager")
        secret_name = secret_name or env_var_name

        # Allow region override from environment
        region = os.getenv('AWS_REGION', aws_region)

        secret_value = get_secret_from_aws(secret_name, region=region)
        if secret_value:
            logger.info(f"Successfully retrieved {env_var_name} from AWS Secrets Manager (region: {region})")
            return secret_value
        else:
            logger.warning(f"Failed to retrieve {env_var_name} from AWS Secrets Manager (secret: {secret_name})")
    else:
        logger.info(f"Not in AWS environment, skipping Secrets Manager for {env_var_name}")

    logger.warning(f"{env_var_name} is not set and not found in Secrets Manager")
    return ""