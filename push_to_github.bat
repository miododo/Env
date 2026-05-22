@echo off
chcp 65001 >nul
cd /d "%~dp0"

set REPO=miododo/env-ai-validator

where git >nul 2>nul
if errorlevel 1 (
  echo [ERROR] 未找到 git，请先安装 Git for Windows。
  pause
  exit /b 1
)

where gh >nul 2>nul
if errorlevel 1 (
  echo [ERROR] 未找到 GitHub CLI，请先安装 gh：https://cli.github.com/
  pause
  exit /b 1
)

if not exist ".git" (
  git init
  git branch -M main
  git add .
  git commit -m "Initial release with verification history"
)

gh auth status >nul 2>nul
if errorlevel 1 (
  echo [INFO] 当前 GitHub CLI 未登录，即将打开登录流程。
  gh auth login
)

git remote get-url origin >nul 2>nul
if errorlevel 1 (
  git remote add origin https://github.com/%REPO%.git
)

echo [INFO] 正在创建并推送到 GitHub 仓库：%REPO%
gh repo view %REPO% >nul 2>nul
if errorlevel 1 (
  gh repo create %REPO% --public --source . --remote origin --push
) else (
  git push -u origin main
)

echo.
echo [OK] GitHub 上传流程已完成或已进入 GitHub 授权确认。
echo 仓库地址：https://github.com/%REPO%
pause
