bucket         = "whisper-ai-terraform-state-hd7dv5kf"
key            = "environments/staging/terraform.tfstate"
region         = "ap-southeast-2"
dynamodb_table = "whisper-ai-terraform-state-lock"
encrypt        = true
kms_key_id     = "arn:aws:kms:ap-southeast-2:682356775509:key/14db0efc-595b-4c76-8cde-4cfcfcf4928e"
