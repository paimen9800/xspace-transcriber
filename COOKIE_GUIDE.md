# Twitter/X Cookie取得ガイド

## ⚠️ 重要な注意事項

twspace-dlは**16進数のみのCookie値**を要求しますが、実際のTwitter Cookieは通常16進数ではありません。
以下の方法で正しい形式のCookieを取得してください。

---

## 🎯 方法1: Cookie Editor（推奨）

### インストール
- **Chrome**: https://chromewebstore.google.com/detail/cookie-editor/hlkenndednhfkekhgcdicdfddnkalmdm

### 手順
1. Twitter/X (https://twitter.com または https://x.com) にログイン
2. Cookie Editorアイコンをクリック
3. 検索欄で「auth_token」を検索
4. 値をコピー（40文字の16進数であることを確認）
5. 検索欄で「ct0」を検索
6. 値をコピー（160文字の16進数であることを確認）

### Netscape形式で保存
以下の形式でファイルを作成：

```
# Netscape HTTP Cookie File
.twitter.com	TRUE	/	TRUE	0	auth_token	<40文字の16進数>
.twitter.com	TRUE	/	FALSE	0	ct0	<160文字の16進数>
```

**重要**: タブ文字（`\t`）で区切る必要があります（スペースではない）

---

## 方法2: ブラウザのDevToolsから直接取得

### 手順
1. Twitter/X にログイン
2. F12キーを押してDevToolsを開く
3. 「Application」タブ → 「Cookies」→「https://twitter.com」
4. `auth_token` を探す
   - **値が40文字の16進数（0-9, a-f）であることを確認**
   - そうでない場合、この方法は使えません
5. `ct0` を探す
   - **値が160文字の16進数であることを確認**

### 例
```
auth_token: 1a2b3c4d5e6f7890abcdef1234567890abcdef12
ct0: aaaaaaaaaaaaaaaa... (160文字)
```

---

## ❌ よくある間違い

### 間違い1: 16進数でないCookie
```
auth_token: MTIzNDU2Nzg5MGFiY2RlZg==  ← これはBase64形式（NG）
ct0: abc_123_XYZ  ← 大文字や記号が含まれている（NG）
```

### 間違い2: スペース区切り
```
.twitter.com TRUE / TRUE 0 auth_token value  ← スペース区切り（NG）
```

正しくはタブ区切り：
```
.twitter.com[TAB]TRUE[TAB]/[TAB]TRUE[TAB]0[TAB]auth_token[TAB]value
```

---

## 🔍 Cookie値の検証方法

Cookieが正しい形式か確認：

```bash
# auth_tokenは40文字の16進数
echo "your_auth_token_here" | grep -E '^[0-9a-f]{40}$'

# ct0は160文字の16進数
echo "your_ct0_here" | grep -E '^[0-9a-f]{160}$'
```

出力があれば正しい形式です。

---

## 📞 サポート

Cookieの形式が合わない場合：
1. yt-dlpへの切り替えを検討
2. Ryusei.io (https://twspace-dl.tools.ryusei.io/) を手動で使用
3. GitHubでIssueを報告

---

## Sources:
- [twspace-dl Issue #98: cookies.txt format](https://github.com/HoloArchivists/twspace-dl/issues/98)
- [Cookie Editor Chrome Extension](https://chromewebstore.google.com/detail/cookie-editor/hlkenndednhfkekhgcdicdfddnkalmdm)
