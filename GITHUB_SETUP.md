# GitHub Setup Instructions

## Step 1: Create Repository on GitHub

1. Go to https://github.com/new
2. Repository name: `StockSentimentApp` (or your preferred name)
3. Description: "Stock sentiment analysis app with ARIMAX forecasting"
4. Choose Public or Private
5. **DO NOT** check "Initialize with README" (we already have files)
6. Click "Create repository"

## Step 2: Connect and Push

After creating the repository, GitHub will show you commands. Use these:

```bash
# Add the remote (replace YOUR_USERNAME with your GitHub username)
git remote add origin https://github.com/YOUR_USERNAME/StockSentimentApp.git

# Rename branch to main (if needed)
git branch -M main

# Push to GitHub
git push -u origin main
```

If you're on the "ADHD-app" branch and want to keep it:
```bash
git remote add origin https://github.com/YOUR_USERNAME/StockSentimentApp.git
git push -u origin ADHD-app
```

## Alternative: Using SSH

If you have SSH keys set up:
```bash
git remote add origin git@github.com:YOUR_USERNAME/StockSentimentApp.git
git push -u origin main
```

## Troubleshooting

If you get an error about the branch name, rename it:
```bash
git branch -M main
```

If you need to set your git user info first:
```bash
git config --global user.name "Your Name"
git config --global user.email "your.email@example.com"
```

