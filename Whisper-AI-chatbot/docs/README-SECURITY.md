# 🔒 Security Setup Guide

This repository includes comprehensive **shell-based** security measures to prevent secrets and sensitive data from being committed.

## 🚀 Quick Setup

Run the automated setup script:

```bash
./scripts/setup-pre-commit.sh
```

This will install and configure:
- Shell-based pre-commit hooks (no Python dependencies!)
- Secret detection patterns
- AWS credentials detection
- Private key detection
- File validation checks

## 🛠️ Manual Setup

The hooks are pure shell scripts located in `.git/hooks/`:

```bash
# Make hooks executable
chmod +x .git/hooks/pre-commit
chmod +x .git/hooks/check-*.sh

# Test the setup
./scripts/test-hooks.sh
```

## 🔍 Security Features

### Shell-Based Secret Detection
- **AWS credentials** (AKIA keys, secret access keys, session tokens)
- **Private keys** (SSH, SSL, PEM, PKCS#12)
- **API tokens** (GitHub, OpenAI, JWT, etc.)
- **Database URLs** with credentials
- **High-entropy strings** that look like secrets
- **Common secret file patterns** (.pem, .key, credentials, etc.)

### Code Quality Checks
- **Terraform** syntax validation and formatting
- **YAML/JSON** syntax validation
- **Shell script** validation with shellcheck integration
- **Large file** detection (configurable size limits)
- **Whitespace** and formatting checks
- **Binary file** detection and warnings

### Infrastructure Security
- **Terraform security** patterns (hardcoded secrets, open security groups)
- **File permission** checks for scripts
- **Dangerous command** detection in shell scripts

## 📋 Usage

### Automatic (Recommended)
Hooks run automatically on every commit:
```bash
git add .
git commit -m "Your commit message"
# Hooks run automatically and block commit if issues found
```

### Manual Scanning
```bash
# Scan for secrets
./scripts/check-secrets.sh

# Scan specific directory
./scripts/check-secrets.sh infra/

# Update baseline for false positives
./scripts/check-secrets.sh -u

# Fix formatting issues
./scripts/check-secrets.sh -f
```

### Pre-commit Commands
```bash
# Run all hooks
pre-commit run --all-files

# Run specific hook
pre-commit run detect-secrets

# Update hook versions
pre-commit autoupdate

# Skip hooks (emergency only)
git commit --no-verify -m "Emergency commit"
```

## 🚫 What Gets Blocked

The hooks will prevent commits containing:

- AWS access keys: `AKIA...`
- AWS secret keys: `40-character base64 strings`
- Private keys: `-----BEGIN PRIVATE KEY-----`
- GitHub tokens: `ghp_...`, `ghs_...`
- OpenAI keys: `sk-...`
- High-entropy strings that look like secrets
- Large files (>1MB by default)
- Common secret file patterns

## ✅ Best Practices

### Use Environment Variables
```bash
# ❌ Don't do this
export DATABASE_URL="postgresql://user:password@localhost/db"

# ✅ Do this
export DATABASE_URL="${DATABASE_URL}"
```

### Use Example Files
```bash
# Create example configurations
cp .env .env.example
cp terraform.tfvars terraform.tfvars.example

# Remove sensitive values
sed -i 's/=.*/=REPLACE_WITH_YOUR_VALUE/' .env.example
```

### Mark Terraform Variables as Sensitive
```hcl
variable "database_password" {
  description = "Database password"
  type        = string
  sensitive   = true
}
```

## 🔧 Configuration

### Customize Secret Detection
Edit `.secrets.baseline` to add exceptions:
```bash
# Add false positive to baseline
detect-secrets scan --baseline .secrets.baseline --update
```

### Modify Pre-commit Config
Edit `.pre-commit-config.yaml` to:
- Add/remove hooks
- Change file patterns
- Adjust tool configurations

### Update .gitignore
Ensure sensitive files are ignored:
```gitignore
# Secrets
*.tfvars
.env
.aws/
*.pem
*.key
```

## 🚨 If Secrets Are Detected

1. **Don't panic** - the hooks prevented the commit
2. **Remove the secret** from your code
3. **Use environment variables** or secure storage
4. **Add to .gitignore** if it's a file type
5. **Update baseline** if it's a false positive

### Remove from Git History (if already committed)
```bash
# Remove file from history
git filter-branch --force --index-filter \
  'git rm --cached --ignore-unmatch path/to/secret/file' \
  --prune-empty --tag-name-filter cat -- --all

# Force push (be careful!)
git push --force --all
```

## 🔄 CI/CD Integration

The security checks also run in CI/CD:

### GitHub Actions
```yaml
- name: Run security checks
  run: |
    pip install pre-commit
    pre-commit run --all-files
```

### GitLab CI
```yaml
security_scan:
  script:
    - pip install pre-commit
    - pre-commit run --all-files
```

## 📊 Monitoring

### Check Security Status
```bash
# View current baseline
cat .secrets.baseline

# Check for new secrets
detect-secrets scan --baseline .secrets.baseline

# Generate security report
./scripts/check-secrets.sh -v > security-report.txt
```

### Regular Maintenance
```bash
# Update tools monthly
pre-commit autoupdate

# Scan entire repository
pre-commit run --all-files

# Update baseline as needed
detect-secrets scan --baseline .secrets.baseline --update
```

## 🆘 Troubleshooting

### Common Issues

**Hook installation fails:**
```bash
# Check Python version
python3 --version

# Reinstall pre-commit
pip uninstall pre-commit
pip install pre-commit
pre-commit install
```

**False positives:**
```bash
# Add to baseline
detect-secrets scan --baseline .secrets.baseline --update

# Or add inline comment
password = "fake-password-for-testing"  # pragma: allowlist secret
```

**Hooks too slow:**
```bash
# Run specific hooks only
pre-commit run detect-secrets

# Skip hooks temporarily
export SKIP=terraform_checkov
git commit -m "Skip slow checks"
```

## 📚 Additional Resources

- [Security Guidelines](docs/SECURITY.md) - Comprehensive security documentation
- [Pre-commit Documentation](https://pre-commit.com/)
- [detect-secrets Documentation](https://github.com/Yelp/detect-secrets)
- [AWS Security Best Practices](https://aws.amazon.com/security/)

## 🤝 Contributing

When contributing:
1. Ensure pre-commit hooks are installed
2. Run security checks before submitting PRs
3. Don't commit real secrets (use examples)
4. Update documentation if adding new security measures

## 📞 Support

For security issues:
- Check [troubleshooting section](#-troubleshooting)
- Review [security guidelines](docs/SECURITY.md)
- Contact security team for sensitive issues