# FlaskWebsite

個人作品與部落格網站，使用 Python 3.12。

## 本機執行

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
$env:SECRET_KEY = .\.venv\Scripts\python -c "import secrets; print(secrets.token_hex(32))"
.\.venv\Scripts\python -m flask --app main run
```

預設在 `instance/blog.db` 建立空白 SQLite 資料庫。使用既有資料時，請先備份，再將 `DATABASE_URL` 指向同一個持久化資料庫。使用 SQLite 時請指定絕對路徑，例如 `sqlite:///C:/data/blog.db`。Flask-SQLAlchemy 3 會將相對 SQLite 路徑解析到 `instance/`。

## 管理員與部署

用網站註冊所需的管理員帳號。確認帳號屬於預期管理員後，在相同的環境與資料庫執行以下指令。使用既有資料庫時，也需要為原管理員執行一次。首次啟動會新增 `blog_admins` 資料表，既有帳號及文章可沿用。

```powershell
.\.venv\Scripts\python -m flask --app main grant-admin admin@example.com
```

部署時設定穩定且保密的 `SECRET_KEY` 和持久化的 `DATABASE_URL`。HTTPS 環境設定 `SESSION_COOKIE_SECURE=1`，Fly.io 設定已包含此項。可選的 `CWA_API_KEY` 用於首頁天氣，未提供時顯示暫無資料。聯絡表單沿用 `gmail_password`。管理員可在文章編輯器輸入 HTML，網站會在顯示時保留允許的標籤與屬性。
