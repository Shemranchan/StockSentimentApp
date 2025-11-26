# How to Push to GitHub

## Step 1: Create Personal Access Token
1. Go to: https://github.com/settings/tokens/new
2. Name: `StockSentimentApp`
3. Select scope: **repo** (full control of private repositories)
4. Click "Generate token"
5. **COPY THE TOKEN** (you won't see it again!)

## Step 2: Push Your Code

Run this command in PowerShell:
```powershell
cd C:\Users\chans\StockSentimentAppFolder
git push -u origin main
```

When prompted:
- **Username**: `Shemranchan`
- **Password**: Paste your Personal Access Token (NOT your GitHub password)

## Alternative: Use Token in URL (one-time)

If you prefer, you can include the token in the URL:
cd C:\Users\chans\StockSentimentAppFolder; git add PUSH_INSTRUCTIONS.md
git push -u origin main
```

## Troubleshooting

If you get authentication errors:
- Make sure you're using the token, not your password
- Check that the token has `repo` permissions
- Try creating a new token if the old one expired

## Your Repository
https://github.com/Shemranchan/StockSentimentApp

