'use client'

import { useState, useEffect } from 'react'
import { Upload, CheckCircle2, XCircle, AlertCircle, Trash2, RefreshCw, Key, Home } from 'lucide-react'
import Link from 'next/link'

type CookieStatus = {
  configured: boolean
  valid: boolean | null
  auth_token_present: boolean
  ct0_present: boolean
  error: string | null
}

type GeminiKeyStatus = {
  configured: boolean
  valid: boolean | null
  key_preview: string | null
  error: string | null
}

export default function AdminPage() {
  const [status, setStatus] = useState<CookieStatus | null>(null)
  const [geminiStatus, setGeminiStatus] = useState<GeminiKeyStatus | null>(null)
  const [loading, setLoading] = useState(false)
  const [uploadMethod, setUploadMethod] = useState<'file' | 'text'>('file')
  const [cookieText, setCookieText] = useState('')
  const [geminiKey, setGeminiKey] = useState('')
  const [message, setMessage] = useState<{ type: 'success' | 'error', text: string } | null>(null)
  const [geminiMessage, setGeminiMessage] = useState<{ type: 'success' | 'error', text: string } | null>(null)

  const fetchStatus = async () => {
    try {
      const response = await fetch('/api/admin/cookies/status')
      const data = await response.json()
      setStatus(data)
    } catch (error) {
      console.error('Failed to fetch cookie status:', error)
    }
  }

  const fetchGeminiStatus = async () => {
    try {
      const response = await fetch('/api/admin/gemini-key/status')
      const data = await response.json()
      setGeminiStatus(data)
    } catch (error) {
      console.error('Failed to fetch Gemini key status:', error)
    }
  }

  useEffect(() => {
    fetchStatus()
    fetchGeminiStatus()
  }, [])

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return

    setLoading(true)
    setMessage(null)

    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await fetch('/api/admin/cookies/upload', {
        method: 'POST',
        body: formData,
      })

      if (response.ok) {
        const data = await response.json()
        setMessage({ type: 'success', text: data.message })
        await fetchStatus()
      } else {
        const error = await response.json()
        setMessage({ type: 'error', text: error.detail })
      }
    } catch (error) {
      setMessage({ type: 'error', text: 'アップロードに失敗しました' })
    } finally {
      setLoading(false)
    }
  }

  const handleTextSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setMessage(null)

    try {
      const response = await fetch('/api/admin/cookies/text', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content: cookieText }),
      })

      if (response.ok) {
        const data = await response.json()
        setMessage({ type: 'success', text: data.message })
        setCookieText('')
        await fetchStatus()
      } else {
        const error = await response.json()
        setMessage({ type: 'error', text: error.detail })
      }
    } catch (error) {
      setMessage({ type: 'error', text: '設定に失敗しました' })
    } finally {
      setLoading(false)
    }
  }

  const handleDelete = async () => {
    if (!confirm('本当にCookieを削除しますか？')) return

    setLoading(true)
    setMessage(null)

    try {
      const response = await fetch('/api/admin/cookies', {
        method: 'DELETE',
      })

      if (response.ok) {
        const data = await response.json()
        setMessage({ type: 'success', text: data.message })
        await fetchStatus()
      } else {
        setMessage({ type: 'error', text: '削除に失敗しました' })
      }
    } catch (error) {
      setMessage({ type: 'error', text: '削除に失敗しました' })
    } finally {
      setLoading(false)
    }
  }

  const handleGeminiKeySubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setGeminiMessage(null)

    try {
      const response = await fetch('/api/admin/gemini-key', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ api_key: geminiKey }),
      })

      if (response.ok) {
        const data = await response.json()
        setGeminiMessage({ type: 'success', text: data.message })
        setGeminiKey('')
        await fetchGeminiStatus()
      } else {
        const error = await response.json()
        setGeminiMessage({ type: 'error', text: error.detail })
      }
    } catch (error) {
      setGeminiMessage({ type: 'error', text: '設定に失敗しました' })
    } finally {
      setLoading(false)
    }
  }

  const handleGeminiKeyDelete = async () => {
    if (!confirm('本当にGemini APIキーを削除しますか？')) return

    setLoading(true)
    setGeminiMessage(null)

    try {
      const response = await fetch('/api/admin/gemini-key', {
        method: 'DELETE',
      })

      if (response.ok) {
        const data = await response.json()
        setGeminiMessage({ type: 'success', text: data.message })
        await fetchGeminiStatus()
      } else {
        setGeminiMessage({ type: 'error', text: '削除に失敗しました' })
      }
    } catch (error) {
      setGeminiMessage({ type: 'error', text: '削除に失敗しました' })
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 py-12 px-4">
      <div className="max-w-4xl mx-auto">
        <div className="mb-8">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900 mb-2">管理画面</h1>
              <p className="text-gray-600">システム設定</p>
            </div>
            <Link
              href="/"
              className="flex items-center gap-2 bg-white hover:bg-gray-50 text-gray-700 font-semibold py-3 px-6 rounded-lg shadow-md transition-colors border border-gray-200"
            >
              <Home size={20} />
              ホームに戻る
            </Link>
          </div>
        </div>

        {/* Gemini API Key Section */}
        <div className="bg-white rounded-lg shadow-lg p-6 mb-6">
          <div className="flex items-center gap-2 mb-4">
            <Key className="text-blue-600" size={24} />
            <h2 className="text-xl font-semibold text-gray-900">Gemini API キー</h2>
            <button
              onClick={fetchGeminiStatus}
              className="ml-auto p-2 hover:bg-gray-100 rounded-lg transition-colors"
              disabled={loading}
            >
              <RefreshCw className={`w-5 h-5 ${loading ? 'animate-spin' : ''}`} />
            </button>
          </div>

          {geminiStatus && (
            <div className="space-y-3 mb-6">
              <div className="flex items-center gap-3">
                {geminiStatus.configured ? (
                  <CheckCircle2 className="text-green-500" size={20} />
                ) : (
                  <XCircle className="text-red-500" size={20} />
                )}
                <span className="font-medium">
                  {geminiStatus.configured ? 'APIキー設定済み' : 'APIキー未設定'}
                </span>
              </div>

              {geminiStatus.configured && geminiStatus.valid && geminiStatus.key_preview && (
                <div className="ml-8 text-sm text-gray-600">
                  プレビュー: <code className="bg-gray-100 px-2 py-1 rounded">{geminiStatus.key_preview}</code>
                </div>
              )}

              {geminiStatus.error && (
                <div className="bg-red-50 border border-red-200 rounded-lg p-3 mt-3">
                  <p className="text-sm text-red-700">{geminiStatus.error}</p>
                </div>
              )}
            </div>
          )}

          {/* Gemini Message */}
          {geminiMessage && (
            <div
              className={`rounded-lg p-4 mb-6 ${
                geminiMessage.type === 'success'
                  ? 'bg-green-50 border border-green-200'
                  : 'bg-red-50 border border-red-200'
              }`}
            >
              <div className="flex items-start gap-3">
                {geminiMessage.type === 'success' ? (
                  <CheckCircle2 className="text-green-500 flex-shrink-0 mt-0.5" size={20} />
                ) : (
                  <AlertCircle className="text-red-500 flex-shrink-0 mt-0.5" size={20} />
                )}
                <p className={geminiMessage.type === 'success' ? 'text-green-700' : 'text-red-700'}>
                  {geminiMessage.text}
                </p>
              </div>
            </div>
          )}

          <form onSubmit={handleGeminiKeySubmit}>
            <input
              type="text"
              value={geminiKey}
              onChange={(e) => setGeminiKey(e.target.value)}
              placeholder="AIza... で始まるGemini APIキーを入力"
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent font-mono text-sm"
              required
              disabled={loading}
            />
            <div className="flex gap-3 mt-4">
              <button
                type="submit"
                disabled={loading || !geminiKey}
                className="flex-1 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white font-semibold py-3 px-6 rounded-lg transition-colors"
              >
                {loading ? '設定中...' : 'APIキーを設定'}
              </button>
              {geminiStatus?.configured && (
                <button
                  type="button"
                  onClick={handleGeminiKeyDelete}
                  disabled={loading}
                  className="bg-red-600 hover:bg-red-700 disabled:bg-gray-400 text-white font-semibold py-3 px-6 rounded-lg transition-colors flex items-center gap-2"
                >
                  <Trash2 size={20} />
                  削除
                </button>
              )}
            </div>
          </form>

          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mt-4">
            <h3 className="font-semibold text-blue-900 mb-2">📋 Gemini APIキー取得方法</h3>
            <ol className="space-y-1 text-sm text-blue-800">
              <li>
                1.{' '}
                <a
                  href="https://makersuite.google.com/app/apikey"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="underline hover:text-blue-600"
                >
                  Google AI Studio
                </a>
                にアクセス
              </li>
              <li>2. 「Get API key」→「Create API key」をクリック</li>
              <li>3. 生成されたAPIキー（AIza...）をコピーして上記に貼り付け</li>
            </ol>
          </div>
        </div>

        {/* Cookie Section */}
        <div className="bg-white rounded-lg shadow-lg p-6 mb-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-semibold text-gray-900">Twitter/X Cookie</h2>
            <button
              onClick={fetchStatus}
              className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
              disabled={loading}
            >
              <RefreshCw className={`w-5 h-5 ${loading ? 'animate-spin' : ''}`} />
            </button>
          </div>

          {status && (
            <div className="space-y-3">
              <div className="flex items-center gap-3">
                {status.configured ? (
                  <CheckCircle2 className="text-green-500" size={20} />
                ) : (
                  <XCircle className="text-red-500" size={20} />
                )}
                <span className="font-medium">
                  {status.configured ? 'Cookie設定済み' : 'Cookie未設定'}
                </span>
              </div>

              {status.configured && (
                <>
                  <div className="flex items-center gap-3">
                    {status.valid ? (
                      <CheckCircle2 className="text-green-500" size={20} />
                    ) : (
                      <XCircle className="text-red-500" size={20} />
                    )}
                    <span className="font-medium">
                      {status.valid ? '検証: 成功' : '検証: 失敗'}
                    </span>
                  </div>

                  <div className="ml-8 space-y-2 text-sm text-gray-600">
                    <div>auth_token: {status.auth_token_present ? '✓' : '✗'}</div>
                    <div>ct0: {status.ct0_present ? '✓' : '✗'}</div>
                  </div>

                  {status.error && (
                    <div className="bg-red-50 border border-red-200 rounded-lg p-3 mt-3">
                      <p className="text-sm text-red-700">{status.error}</p>
                    </div>
                  )}
                </>
              )}
            </div>
          )}
        </div>

        {/* Message */}
        {message && (
          <div
            className={`rounded-lg p-4 mb-6 ${
              message.type === 'success'
                ? 'bg-green-50 border border-green-200'
                : 'bg-red-50 border border-red-200'
            }`}
          >
            <div className="flex items-start gap-3">
              {message.type === 'success' ? (
                <CheckCircle2 className="text-green-500 flex-shrink-0 mt-0.5" size={20} />
              ) : (
                <AlertCircle className="text-red-500 flex-shrink-0 mt-0.5" size={20} />
              )}
              <p className={message.type === 'success' ? 'text-green-700' : 'text-red-700'}>
                {message.text}
              </p>
            </div>
          </div>
        )}

        {/* Upload Section */}
        <div className="bg-white rounded-lg shadow-lg p-6 mb-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Cookie設定</h2>

          {/* Method Toggle */}
          <div className="flex gap-2 mb-6">
            <button
              onClick={() => setUploadMethod('file')}
              className={`flex-1 py-2 px-4 rounded-lg transition-colors ${
                uploadMethod === 'file'
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              ファイルアップロード
            </button>
            <button
              onClick={() => setUploadMethod('text')}
              className={`flex-1 py-2 px-4 rounded-lg transition-colors ${
                uploadMethod === 'text'
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              テキスト入力
            </button>
          </div>

          {uploadMethod === 'file' ? (
            <div>
              <label className="block">
                <div className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center hover:border-blue-500 transition-colors cursor-pointer">
                  <Upload className="mx-auto mb-3 text-gray-400" size={48} />
                  <p className="text-gray-700 font-medium mb-1">
                    Cookieファイルをドラッグ&ドロップ
                  </p>
                  <p className="text-sm text-gray-500">または クリックしてファイルを選択</p>
                </div>
                <input
                  type="file"
                  accept=".txt"
                  onChange={handleFileUpload}
                  className="hidden"
                  disabled={loading}
                />
              </label>
            </div>
          ) : (
            <form onSubmit={handleTextSubmit}>
              <textarea
                value={cookieText}
                onChange={(e) => setCookieText(e.target.value)}
                placeholder="Netscape形式のCookieテキストを貼り付け&#10;&#10;例:&#10;.twitter.com	TRUE	/	TRUE	0	auth_token	your_auth_token_here&#10;.twitter.com	TRUE	/	FALSE	0	ct0	your_ct0_token_here"
                className="w-full h-64 px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent font-mono text-sm"
                required
                disabled={loading}
              />
              <button
                type="submit"
                disabled={loading || !cookieText}
                className="w-full mt-4 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white font-semibold py-3 px-6 rounded-lg transition-colors"
              >
                {loading ? '設定中...' : 'Cookieを設定'}
              </button>
            </form>
          )}
        </div>

        {/* Delete Section */}
        {status?.configured && (
          <div className="bg-white rounded-lg shadow-lg p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">危険な操作</h2>
            <button
              onClick={handleDelete}
              disabled={loading}
              className="flex items-center gap-2 bg-red-600 hover:bg-red-700 disabled:bg-gray-400 text-white font-semibold py-3 px-6 rounded-lg transition-colors"
            >
              <Trash2 size={20} />
              Cookieを削除
            </button>
          </div>
        )}

        {/* Instructions */}
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-6 mt-6">
          <h3 className="font-semibold text-blue-900 mb-3">📋 Cookie取得方法</h3>
          <ol className="space-y-2 text-sm text-blue-800">
            <li>
              1. Chrome拡張機能「
              <a
                href="https://chromewebstore.google.com/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc"
                target="_blank"
                rel="noopener noreferrer"
                className="underline hover:text-blue-600"
              >
                Get cookies.txt LOCALLY
              </a>
              」をインストール
            </li>
            <li>2. Twitter/X（twitter.com または x.com）にログイン</li>
            <li>3. 拡張機能でNetscape形式のCookieをエクスポート</li>
            <li>4. 上記のフォームからアップロードまたはテキスト入力</li>
          </ol>
        </div>
      </div>
    </main>
  )
}
