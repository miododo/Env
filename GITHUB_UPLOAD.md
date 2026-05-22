# GitHub 上传说明

目标仓库：

```text
https://github.com/miododo/env-ai-validator
```

当前环境已经准备好本地 Git 仓库和提交，但本机 GitHub CLI 尚未登录，GitHub 连接器当前也没有“创建新仓库”的写接口。因此第一次上传需要你完成一次 GitHub 授权。

## 方法一：双击脚本

在项目根目录双击：

```bat
push_to_github.bat
```

脚本会执行：

1. 检查 `git` 和 `gh`；
2. 如未登录，运行 `gh auth login`；
3. 创建公开仓库 `miododo/env-ai-validator`；
4. 推送 `main` 分支。

## 方法二：手动命令

```bat
cd /d C:\Users\Lenovo\Desktop\env-ai-validator-github
gh auth login
gh repo create miododo/env-ai-validator --public --source . --remote origin --push
```

如果你已经在网页上创建了空仓库，则执行：

```bat
cd /d C:\Users\Lenovo\Desktop\env-ai-validator-github
git remote add origin https://github.com/miododo/env-ai-validator.git
git push -u origin main
```

## 已排除内容

`.gitignore` 已排除：

- `.env` 和密钥文件；
- `integrated_runtime/uploads` 上传文件；
- `integrated_runtime/exports` 导出结果；
- `integrated_runtime/history` 历史 SQLite 数据库；
- `.venv`、`build`、`dist`、缓存和日志。

这样上传到 GitHub 的是源码、配置模板、标准库、公式库和示例数据，不包含真实 API Key 或历史核验数据。
