# Xスペース文字起こしシステム

X（旧Twitter）のスペース（音声配信）を自動的にダウンロードし、AI技術を用いて文字起こしを行うWebアプリケーションです。

## 主な機能

- ✅ XスペースのURLから音声を自動ダウンロード
- ✅ Google Gemini APIを使用した高精度文字起こし
- ✅ タイムスタンプ付きテキスト出力
- ✅ リアルタイム進行状況表示
- ✅ 音声ファイルとテキストファイルのダウンロード
- ✅ Docker環境で簡単セットアップ

## 技術スタック

### フロントエンド
- **Next.js 14** (App Router)
- **TypeScript**
- **Tailwind CSS**
- **Axios**

### バックエンド
- **FastAPI** (Python)
- **Celery** (非同期タスク処理)
- **Redis** (キュー管理)
- **PostgreSQL** (データベース)
- **Google Gemini API v0.8.3** (文字起こし)
- **yt-dlp 2024.12.13** (音声ダウンロード)

### インフラ
- **Docker & Docker Compose**

## 必要な環境

- Docker 24.0+
- Docker Compose 2.0+
- Google Gemini APIキー
- Twitter/X アカウント（クッキー認証用）

## セットアップ

### 1. リポジトリのクローン

\`\`\`bash
git clone <repository-url>
cd xspace-transcriber
\`\`\`

### 2. 環境変数の設定

\`\`\`bash
cp .env.example .env
\`\`\`

`.env` ファイルを編集して、Google Gemini APIキーを設定してください：

\`\`\`bash
GEMINI_API_KEY=your-gemini-api-key-here
\`\`\`

### 3. Twitter/X認証クッキーの設定（重要）

Xスペースをダウンロードするには、Twitter/Xの認証クッキーが必要です。

**システム管理者向けの設定方法（推奨）:**

1. **Dockerを起動**
   \`\`\`bash
   docker compose up -d
   \`\`\`

2. **管理画面にアクセス**
   - ブラウザで http://localhost:3002/admin にアクセス

3. **Cookieを設定**
   - Chrome拡張機能「[Get cookies.txt LOCALLY](https://chrome.google.com/webstore/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc)」をインストール
   - Twitter/X（twitter.com または x.com）にログイン
   - 拡張機能でNetscape形式のCookieをエクスポート
   - 管理画面からファイルアップロードまたはテキスト貼り付けで設定

**手動設定方法（上級者向け）:**

1. **ブラウザ拡張機能のインストール**
   - Chrome: [Get cookies.txt LOCALLY](https://chrome.google.com/webstore/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc)
   - Firefox: [cookies.txt](https://addons.mozilla.org/en-US/firefox/addon/cookies-txt/)

2. **Twitter/Xにログイン**
   - ブラウザで [twitter.com](https://twitter.com) または [x.com](https://x.com) にログイン

3. **クッキーのエクスポート**
   - インストールした拡張機能を使用して、twitter.comのクッキーをエクスポート
   - Netscape形式でエクスポートされます

4. **クッキーファイルの配置**
   \`\`\`bash
   # エクスポートしたクッキーの内容を以下のファイルに貼り付け
   nano data/twitter_cookies.txt
   # コンテナを再起動
   docker compose restart backend worker
   \`\`\`

**注意事項:**
- ✅ Cookie は**システム全体で共有**されます（すべてのユーザーが同じアカウントで処理）
- ✅ 管理画面から簡単に更新・削除可能
- ⚠️ Cookieファイルには認証情報が含まれているため、セキュアに管理してください
- ⚠️ このファイルをGitにコミットしないでください（.gitignoreに登録済み）
- ⚠️ Cookie有効期限が切れた場合は再エクスポートが必要

### 4. Docker環境の起動

\`\`\`bash
docker compose up -d
\`\`\`

初回起動時はイメージのビルドに時間がかかります（5-10分程度）。

### 5. Cookie設定の確認

管理画面で Cookie が正しく設定されているか確認：

\`\`\`bash
curl http://localhost:8000/api/admin/cookies/status
# {"configured":true,"valid":true,...} が返れば成功
\`\`\`

または、ブラウザで http://localhost:3002/admin にアクセスして確認。

### 6. 動作確認

ブラウザで以下のURLにアクセスしてください：

- **フロントエンド**: http://localhost:3002
- **管理画面**: http://localhost:3002/admin
- **バックエンドAPI**: http://localhost:8000/api/docs

## 使い方

### エンドユーザー向け

1. ブラウザで http://localhost:3002 にアクセス
2. XスペースのURLを入力（例: `https://twitter.com/i/spaces/1abcd...`）
3. 「文字起こしを開始」ボタンをクリック
4. 処理が完了するまで待機（通常1-5分）
5. 完了後、音声プレーヤーで再生、またはファイルをダウンロード

### システム管理者向け

**Cookie管理:**
- http://localhost:3002/admin でCookieの状態確認・更新
- Cookieファイルのアップロード、テキスト入力、削除が可能
- リアルタイムで検証結果を表示

**API経由での管理:**
\`\`\`bash
# Cookie状態確認
curl http://localhost:8000/api/admin/cookies/status

# Cookieをテキストで設定
curl -X POST http://localhost:8000/api/admin/cookies/text \\
  -H "Content-Type: application/json" \\
  -d '{"content":"<Netscape形式のCookie>"}'

# Cookieを削除
curl -X DELETE http://localhost:8000/api/admin/cookies
\`\`\`

## プロジェクト構成

\`\`\`
xspace-transcriber/
├── frontend/                 # Next.js フロントエンド
│   ├── app/                  # App Router
│   ├── components/           # Reactコンポーネント
│   ├── lib/                  # ユーティリティ
│   └── Dockerfile
├── backend/                  # FastAPI バックエンド
│   ├── app/
│   │   ├── api/              # APIルート
│   │   ├── services/         # ビジネスロジック
│   │   ├── workers/          # Celeryタスク
│   │   ├── core/             # 設定
│   │   └── schemas/          # Pydanticスキーマ
│   ├── requirements.txt
│   └── Dockerfile
├── data/                     # データ保存ディレクトリ
├── docker-compose.yml        # Docker Compose設定
├── .env                      # 環境変数
└── README.md
\`\`\`

## API エンドポイント

### ジョブ作成
\`\`\`
POST /api/jobs
Content-Type: application/json

{
  "space_url": "https://twitter.com/i/spaces/1abcd..."
}
\`\`\`

### ジョブ状況確認
\`\`\`
GET /api/jobs/{job_id}
\`\`\`

### ヘルスチェック
\`\`\`
GET /api/health
\`\`\`

## 運用

### ログ確認

\`\`\`bash
# 全サービスのログ
docker compose logs -f

# 特定のサービスのみ
docker compose logs -f backend
docker compose logs -f worker
\`\`\`

### サービスの再起動

\`\`\`bash
docker compose restart
\`\`\`

### サービスの停止

\`\`\`bash
docker compose down
\`\`\`

### データのクリーンアップ

処理済みファイルは24時間後に自動削除されますが、手動で削除する場合：

\`\`\`bash
rm -rf data/files/*
\`\`\`

## トラブルシューティング

### ジョブが進行しない

Celeryワーカーのログを確認：
\`\`\`bash
docker compose logs -f worker
\`\`\`

ワーカーを再起動：
\`\`\`bash
docker compose restart worker
\`\`\`

### 音声ダウンロードエラー

- URLが正しいか確認
- スペースが既にアーカイブされているか確認
- twspace-dlのログを確認

### クッキー認証エラー

- `data/twitter_cookies.txt` ファイルが存在するか確認
- クッキーファイルが正しいNetscape形式か確認
- Twitter/Xにログインしているアカウントのクッキーか確認
- クッキーの有効期限が切れていないか確認（期限切れの場合は再エクスポート）

### 文字起こしエラー

- Google Gemini APIキーが正しく設定されているか確認
- APIクォータが残っているか確認
- バックエンドのログでエラー詳細を確認

## 制限事項

- ライブ配信中のスペースも対応していますが、配信が終了するまで待機します（最大5時間）
- 処理は1ジョブずつ順次実行（同時処理数: 2）
- ファイルは24時間後に自動削除
- 音声ファイルサイズの上限: 500MB
- ライブスペースの処理時間は配信時間に依存します（数時間かかる場合があります）

## ライセンス

MIT License

## 参考資料

- [Google Gemini API](https://ai.google.dev/docs)
- [twspace-dl](https://github.com/HoloArchivists/twspace-dl)
- [FastAPI](https://fastapi.tiangolo.com/)
- [Next.js](https://nextjs.org/)

## 貢献

プルリクエストを歓迎します。大きな変更の場合は、まずissueを開いて変更内容を議論してください。

## サポート

問題が発生した場合は、GitHubのIssueで報告してください。
