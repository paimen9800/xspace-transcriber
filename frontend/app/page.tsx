'use client'

import { useState, useEffect, useCallback } from 'react'
import { apiClient, Job, PreviewResponse } from '@/lib/api-client'
import { Loader2, Download, PlayCircle, FileText, AlertCircle, CheckCircle2, Upload, Settings, Copy, Sparkles, X, ListChecks, Globe, Clock, User } from 'lucide-react'
import Link from 'next/link'
import debounce from 'lodash.debounce'

// Platform icons mapping
const PLATFORM_ICONS: { [key: string]: string } = {
  'X (Twitter) Space': '𝕏',
  'X (Twitter) Broadcast': '𝕏',
  'YouTube': '▶️',
  'Radiko': '📻',
  'stand.fm': '🎙️',
  'Voicy': '🎧',
  'Spotify': '🎵',
  'Apple Podcasts': '🍎',
  'Anchor.fm': '⚓',
  'SoundCloud': '☁️',
  'TikTok': '🎵',
  'Instagram': '📸',
  'Twitch': '📺',
  'ニコニコ動画': '📺',
  'Unknown': '🔗',
}

export default function Home() {
  const [mediaUrl, setMediaUrl] = useState('')
  const [job, setJob] = useState<Job | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isUploading, setIsUploading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [uploadMode, setUploadMode] = useState<'url' | 'file'>('url')
  const [copied, setCopied] = useState(false)
  const [summary, setSummary] = useState<string | null>(null)
  const [isGeneratingSummary, setIsGeneratingSummary] = useState(false)
  const [tasks, setTasks] = useState<string | null>(null)
  const [isGeneratingTasks, setIsGeneratingTasks] = useState(false)

  // Preview state
  const [preview, setPreview] = useState<PreviewResponse | null>(null)
  const [isLoadingPreview, setIsLoadingPreview] = useState(false)
  const [previewError, setPreviewError] = useState<string | null>(null)

  // Debounced preview function
  const fetchPreview = useCallback(
    debounce(async (url: string) => {
      if (!url || !url.startsWith('http')) {
        setPreview(null)
        setPreviewError(null)
        return
      }

      setIsLoadingPreview(true)
      setPreviewError(null)

      try {
        const result = await apiClient.previewUrl(url)
        setPreview(result)
        if (!result.supported && result.error_message) {
          setPreviewError(result.error_message)
        }
      } catch (err: any) {
        setPreviewError('プレビューの取得に失敗しました')
        setPreview(null)
      } finally {
        setIsLoadingPreview(false)
      }
    }, 500),
    []
  )

  // Fetch preview when URL changes
  useEffect(() => {
    if (uploadMode === 'url' && mediaUrl) {
      fetchPreview(mediaUrl)
    } else {
      setPreview(null)
      setPreviewError(null)
    }
  }, [mediaUrl, uploadMode, fetchPreview])

  // Poll job status
  useEffect(() => {
    if (!job || job.status === 'completed' || job.status === 'failed') {
      return
    }

    const interval = setInterval(async () => {
      try {
        const updatedJob = await apiClient.getJob(job.job_id)
        setJob(updatedJob)
      } catch (err) {
        console.error('Failed to fetch job status:', err)
      }
    }, 2000) // Poll every 2 seconds

    return () => clearInterval(interval)
  }, [job])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setIsSubmitting(true)

    try {
      const response = await apiClient.createJob(mediaUrl)
      // Start polling for job status
      const initialJob = await apiClient.getJob(response.job_id)
      setJob(initialJob)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'ジョブの作成に失敗しました')
    } finally {
      setIsSubmitting(false)
    }
  }

  const handleReset = () => {
    setJob(null)
    setMediaUrl('')
    setError(null)
    setUploadMode('url')
    setIsUploading(false)
    setCopied(false)
    setSummary(null)
    setTasks(null)
    setPreview(null)
    setPreviewError(null)
  }

  const handleCopyTranscript = async () => {
    if (!job?.result?.transcript) return

    const transcriptText = job.result.transcript
      .map((segment) => `[${segment.timestamp}] ${segment.text}`)
      .join('\n')

    try {
      await navigator.clipboard.writeText(transcriptText)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch (err) {
      console.error('Failed to copy:', err)
    }
  }

  const handleGenerateSummary = async () => {
    if (!job?.result?.transcript) return

    setIsGeneratingSummary(true)
    try {
      const transcriptText = job.result.transcript
        .map((segment) => `[${segment.timestamp}] ${segment.text}`)
        .join('\n')

      const response = await fetch('/api/summarize', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ transcript: transcriptText }),
      })

      if (!response.ok) {
        throw new Error('要約の生成に失敗しました')
      }

      const data = await response.json()
      setSummary(data.summary)
    } catch (err: any) {
      setError(err.message || '要約の生成に失敗しました')
    } finally {
      setIsGeneratingSummary(false)
    }
  }

  const handleGenerateTasks = async () => {
    if (!job?.result?.transcript) return

    setIsGeneratingTasks(true)
    try {
      const transcriptText = job.result.transcript
        .map((segment) => `[${segment.timestamp}] ${segment.text}`)
        .join('\n')

      const response = await fetch('/api/extract-tasks', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ transcript: transcriptText }),
      })

      if (!response.ok) {
        throw new Error('タスクの抽出に失敗しました')
      }

      const data = await response.json()
      setTasks(data.tasks)
    } catch (err: any) {
      setError(err.message || 'タスクの抽出に失敗しました')
    } finally {
      setIsGeneratingTasks(false)
    }
  }

  const handleCancelJob = async () => {
    if (!job) return

    if (!confirm('処理をキャンセルしますか？')) return

    try {
      await apiClient.deleteJob(job.job_id)
      handleReset()
    } catch (err: any) {
      setError(err.message || 'キャンセルに失敗しました')
    }
  }

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return

    setError(null)
    setIsSubmitting(true)
    setIsUploading(true)

    try {
      const formData = new FormData()
      formData.append('file', file)
      if (mediaUrl) {
        formData.append('space_url', mediaUrl)
      }

      const response = await fetch('/api/upload/audio', {
        method: 'POST',
        body: formData,
      })

      if (!response.ok) {
        const errorData = await response.json()
        throw new Error(errorData.detail || 'アップロードに失敗しました')
      }

      const data = await response.json()
      setIsUploading(false)

      // Start polling for job status
      const initialJob = await apiClient.getJob(data.job_id)
      setJob(initialJob)
    } catch (err: any) {
      setError(err.message || 'ファイルのアップロードに失敗しました')
      setIsUploading(false)
    } finally {
      setIsSubmitting(false)
    }
  }

  const getPlatformIcon = (platform: string) => {
    return PLATFORM_ICONS[platform] || '🔗'
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 py-12 px-4">
      <div className="max-w-4xl mx-auto">
        <div className="text-center mb-12">
          <div className="flex justify-end mb-4">
            <Link
              href="/admin"
              className="flex items-center gap-2 bg-white hover:bg-gray-50 text-gray-700 font-semibold py-2.5 px-5 rounded-lg shadow-md transition-colors border border-gray-200"
            >
              <Settings size={18} />
              管理画面
            </Link>
          </div>
          <h1 className="text-4xl font-bold text-gray-900 mb-4">
            音声文字起こし
          </h1>
          <p className="text-gray-600">
            様々なプラットフォームの音声をAIで文字起こし<br />
            <span className="text-sm">YouTube、Xスペース、Radiko、stand.fm、ポッドキャストなど対応</span>
          </p>
        </div>

        {!job && (
          <div className="bg-white rounded-lg shadow-lg p-8">
            {/* Mode Toggle */}
            <div className="flex gap-2 mb-6">
              <button
                onClick={() => setUploadMode('url')}
                className={`flex-1 py-2 px-4 rounded-lg transition-colors ${
                  uploadMode === 'url'
                    ? 'bg-blue-600 text-white'
                    : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                }`}
              >
                URLから取得
              </button>
              <button
                onClick={() => setUploadMode('file')}
                className={`flex-1 py-2 px-4 rounded-lg transition-colors ${
                  uploadMode === 'file'
                    ? 'bg-blue-600 text-white'
                    : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                }`}
              >
                音声ファイルをアップロード
              </button>
            </div>

            {uploadMode === 'url' ? (
              <form onSubmit={handleSubmit} className="space-y-6">
                <div>
                  <label htmlFor="mediaUrl" className="block text-sm font-medium text-gray-700 mb-2">
                    音声・動画のURL
                  </label>
                  <input
                    type="text"
                    id="mediaUrl"
                    value={mediaUrl}
                    onChange={(e) => setMediaUrl(e.target.value)}
                    placeholder="https://..."
                    className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    required
                    disabled={isSubmitting}
                  />
                </div>

                {/* Preview Loading */}
                {isLoadingPreview && (
                  <div className="flex items-center gap-2 text-gray-500">
                    <Loader2 className="animate-spin" size={16} />
                    <span className="text-sm">URL情報を取得中...</span>
                  </div>
                )}

                {/* Preview Card */}
                {preview && preview.supported && (
                  <div className="bg-gradient-to-r from-gray-50 to-blue-50 rounded-lg p-4 border border-gray-200">
                    <div className="flex gap-4">
                      {preview.thumbnail && (
                        <img
                          src={preview.thumbnail}
                          alt="Thumbnail"
                          className="w-24 h-24 object-cover rounded-lg flex-shrink-0"
                        />
                      )}
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-2">
                          <span className="text-2xl">{getPlatformIcon(preview.platform)}</span>
                          <span className="text-sm font-semibold text-blue-600 bg-blue-100 px-2 py-0.5 rounded">
                            {preview.platform}
                          </span>
                          {preview.is_live && (
                            <span className="text-xs font-semibold text-red-600 bg-red-100 px-2 py-0.5 rounded animate-pulse">
                              LIVE
                            </span>
                          )}
                        </div>
                        <h3 className="font-semibold text-gray-900 truncate mb-1">
                          {preview.title || 'タイトル不明'}
                        </h3>
                        <div className="flex flex-wrap gap-3 text-sm text-gray-600">
                          {preview.uploader && (
                            <div className="flex items-center gap-1">
                              <User size={14} />
                              <span>{preview.uploader}</span>
                            </div>
                          )}
                          {preview.duration_string && (
                            <div className="flex items-center gap-1">
                              <Clock size={14} />
                              <span>{preview.duration_string}</span>
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  </div>
                )}

                {/* Preview Error */}
                {previewError && (
                  <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4 flex items-start gap-3">
                    <AlertCircle className="text-yellow-500 flex-shrink-0 mt-0.5" size={18} />
                    <div>
                      <p className="text-yellow-700 text-sm">{previewError}</p>
                      <p className="text-yellow-600 text-xs mt-1">音声ファイルを直接アップロードすることもできます</p>
                    </div>
                  </div>
                )}

                {error && (
                  <div className="bg-red-50 border border-red-200 rounded-lg p-4 flex items-start gap-3">
                    <AlertCircle className="text-red-500 flex-shrink-0 mt-0.5" />
                    <p className="text-red-700">{error}</p>
                  </div>
                )}

                <button
                  type="submit"
                  disabled={isSubmitting || !mediaUrl || (preview && !preview.supported)}
                  className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white font-semibold py-3 px-6 rounded-lg transition-colors flex items-center justify-center gap-2"
                >
                  {isSubmitting ? (
                    <>
                      <Loader2 className="animate-spin" size={20} />
                      処理中...
                    </>
                  ) : (
                    '文字起こしを開始'
                  )}
                </button>

                {/* Supported platforms */}
                <div className="text-center">
                  <p className="text-xs text-gray-500 mb-2">対応プラットフォーム</p>
                  <div className="flex flex-wrap justify-center gap-2">
                    {['𝕏 Xスペース', '▶️ YouTube', '📻 Radiko', '🎧 Voicy', '🍎 Podcasts', '☁️ SoundCloud'].map((platform) => (
                      <span key={platform} className="text-xs bg-gray-100 text-gray-600 px-2 py-1 rounded">
                        {platform}
                      </span>
                    ))}
                    <span className="text-xs bg-gray-100 text-gray-600 px-2 py-1 rounded">
                      + その他1000以上
                    </span>
                  </div>
                </div>

                {/* Bookmarklet for unsupported sites */}
                <div className="border-t pt-4 mt-4">
                  <details className="text-sm">
                    <summary className="cursor-pointer text-gray-600 hover:text-gray-800 font-medium">
                      💡 対応していないサイト（UTAGE、stand.fm等）の場合
                    </summary>
                    <div className="mt-3 bg-gray-50 rounded-lg p-4 space-y-4">
                      <p className="text-gray-700 text-sm">
                        ブックマークレットで音声URLを自動検出できます：
                      </p>
                      <ol className="list-decimal list-inside text-gray-600 space-y-1 mb-3">
                        <li>下のボタンをブックマークバーにドラッグ</li>
                        <li>音声を<strong>再生してから</strong>クリック</li>
                        <li>コピーされたURLをここに貼り付け</li>
                      </ol>
                      <div className="flex justify-center">
                        <a
                          href="javascript:(function(){var t=[];document.querySelectorAll('audio,video').forEach(function(e){e.currentSrc&&t.push(e.currentSrc);e.src&&t.push(e.src);e.querySelectorAll('source').forEach(function(s){s.src&&t.push(s.src)})});try{document.querySelectorAll('iframe').forEach(function(f){f.contentDocument.querySelectorAll('audio,video').forEach(function(e){e.currentSrc&&t.push(e.currentSrc);e.src&&t.push(e.src)})})}catch(e){}document.querySelectorAll('[data-audio-src],[data-src],[data-url]').forEach(function(e){var s=e.dataset.audioSrc||e.dataset.src||e.dataset.url;if(s&&/\\.(mp3|m4a|wav|aac|ogg|opus|m3u8)/i.test(s))t.push(s)});performance.getEntriesByType('resource').forEach(function(r){if(/\\.(mp3|m4a|aac|wav|ogg|opus|m3u8|mpd)(\\?|$)/i.test(r.name))t.push(r.name)});t=[...new Set(t)].filter(function(u){return u&&u.startsWith('http')});if(t.length>0){var msg=t.length+'件の音声URLを検出:\\n\\n';t.slice(0,5).forEach(function(u,i){msg+=(i+1)+'. '+u.substring(0,60)+'...\\n'});msg+='\\n最初のURLをコピーしました！';navigator.clipboard.writeText(t[0]);alert(msg)}else{alert('音声URLが見つかりません。\\n\\n【対処法】\\n1. 音声を再生してからもう一度試す\\n2. F12→Network→mp3/m4aで検索')}})();"
                          className="inline-block bg-gradient-to-r from-orange-500 to-pink-500 text-white font-semibold py-2 px-4 rounded-lg shadow hover:shadow-md transition-shadow"
                          onClick={(e) => {
                            e.preventDefault()
                            alert('このボタンをブックマークバーにドラッグしてください')
                          }}
                        >
                          🎵 音声URLを検出
                        </a>
                      </div>
                      <p className="text-xs text-gray-500 text-center">
                        ※ ブックマークバー非表示時は Ctrl+Shift+B で表示
                      </p>
                      <div className="bg-blue-50 rounded p-3 text-xs text-blue-800">
                        <strong>検出方法:</strong> DOM内のaudio/video要素 + ネットワークリソース(Performance API)を自動スキャン
                      </div>
                    </div>
                  </details>
                </div>
              </form>
            ) : (
              <div className="space-y-6">
                <div>
                  <label htmlFor="audioFile" className="block text-sm font-medium text-gray-700 mb-2">
                    音声ファイル
                  </label>
                  <div className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center hover:border-blue-500 transition-colors">
                    <Upload className="mx-auto mb-3 text-gray-400" size={48} />
                    <p className="text-gray-700 font-medium mb-1">
                      音声ファイルをドラッグ&ドロップ
                    </p>
                    <p className="text-sm text-gray-500 mb-4">
                      または クリックしてファイルを選択
                    </p>
                    <p className="text-xs text-gray-400">
                      対応形式: M4A, MP3, WAV, AAC, FLAC, OGG (最大500MB)
                    </p>
                    <input
                      type="file"
                      id="audioFile"
                      accept=".m4a,.mp3,.wav,.aac,.flac,.ogg"
                      onChange={handleFileUpload}
                      className="hidden"
                      disabled={isSubmitting}
                    />
                    <label
                      htmlFor="audioFile"
                      className="mt-4 inline-block bg-blue-600 hover:bg-blue-700 text-white font-semibold py-2 px-6 rounded-lg cursor-pointer transition-colors"
                    >
                      ファイルを選択
                    </label>
                  </div>
                </div>

                <div>
                  <label htmlFor="mediaUrlOptional" className="block text-sm font-medium text-gray-700 mb-2">
                    元のURL（任意）
                  </label>
                  <input
                    type="text"
                    id="mediaUrlOptional"
                    value={mediaUrl}
                    onChange={(e) => setMediaUrl(e.target.value)}
                    placeholder="https://... (記録用)"
                    className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    disabled={isSubmitting}
                  />
                </div>

                {error && (
                  <div className="bg-red-50 border border-red-200 rounded-lg p-4 flex items-start gap-3">
                    <AlertCircle className="text-red-500 flex-shrink-0 mt-0.5" />
                    <p className="text-red-700">{error}</p>
                  </div>
                )}

                <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                  <p className="text-sm text-blue-800">
                    💡 ヒント: 対応していないサイトの場合は、音声をダウンロードしてからアップロードしてください
                  </p>
                </div>
              </div>
            )}
          </div>
        )}

        {isUploading && (
          <div className="bg-white rounded-lg shadow-lg p-8">
            <h2 className="text-2xl font-bold text-gray-900 mb-6">アップロード中...</h2>
            <div className="flex items-center justify-center gap-3 mb-4">
              <Loader2 className="animate-spin text-blue-500" size={32} />
              <span className="text-lg">ファイルをアップロードしています...</span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-3">
              <div className="bg-blue-600 h-3 rounded-full animate-pulse" style={{ width: '100%' }}></div>
            </div>
          </div>
        )}

        {!isUploading && job && job.status !== 'completed' && job.status !== 'failed' && (
          <div className="bg-white rounded-lg shadow-lg p-8">
            <h2 className="text-2xl font-bold text-gray-900 mb-6">処理中...</h2>

            <div className="space-y-4 mb-6">
              <div className="flex items-center gap-3">
                {job.current_step === 'queued' ? (
                  <Loader2 className="animate-spin text-blue-500" />
                ) : (
                  <CheckCircle2 className="text-green-500" />
                )}
                <span className={job.current_step === 'queued' ? 'font-semibold' : ''}>
                  URL検証完了
                </span>
              </div>

              <div className="flex items-center gap-3">
                {job.status === 'downloading' ? (
                  <Loader2 className="animate-spin text-blue-500" />
                ) : ['transcribing', 'completed'].includes(job.status) ? (
                  <CheckCircle2 className="text-green-500" />
                ) : (
                  <div className="w-6 h-6 rounded-full border-2 border-gray-300"></div>
                )}
                <span className={job.status === 'downloading' ? 'font-semibold' : ''}>
                  音声ダウンロード中...
                </span>
              </div>

              <div className="flex items-center gap-3">
                {job.status === 'transcribing' ? (
                  <Loader2 className="animate-spin text-blue-500" />
                ) : job.status === 'completed' ? (
                  <CheckCircle2 className="text-green-500" />
                ) : (
                  <div className="w-6 h-6 rounded-full border-2 border-gray-300"></div>
                )}
                <span className={job.status === 'transcribing' ? 'font-semibold' : ''}>
                  文字起こし中...
                </span>
              </div>
            </div>

            <div className="mb-4">
              <div className="w-full bg-gray-200 rounded-full h-3">
                <div
                  className="bg-blue-600 h-3 rounded-full transition-all duration-300"
                  style={{ width: `${job.progress}%` }}
                ></div>
              </div>
              <p className="text-sm text-gray-600 mt-2 text-center">
                {job.progress}%
                {job.estimated_time_remaining && (
                  <span className="ml-2">
                    - 推定残り時間: 約{Math.ceil(job.estimated_time_remaining / 60)}分
                  </span>
                )}
              </p>
            </div>

            {/* キャンセルボタン */}
            <div className="mt-6 border-t pt-6">
              <button
                onClick={handleCancelJob}
                className="w-full bg-red-50 hover:bg-red-100 text-red-700 font-semibold py-3 px-6 rounded-lg transition-colors flex items-center justify-center gap-2 border border-red-200"
              >
                <X size={20} />
                処理をキャンセル
              </button>
              <p className="text-xs text-gray-500 mt-2 text-center">
                間違えて開始した場合はキャンセルできます
              </p>
            </div>
          </div>
        )}

        {job && job.status === 'failed' && (
          <div className="bg-white rounded-lg shadow-lg p-8">
            <div className="bg-red-50 border border-red-200 rounded-lg p-6 mb-6">
              <div className="flex items-start gap-3">
                <AlertCircle className="text-red-500 flex-shrink-0 mt-0.5" size={24} />
                <div>
                  <h3 className="text-lg font-semibold text-red-900 mb-2">処理に失敗しました</h3>
                  <p className="text-red-700">{job.error_message || '不明なエラーが発生しました'}</p>
                </div>
              </div>
            </div>

            <button
              onClick={handleReset}
              className="w-full bg-blue-600 hover:bg-blue-700 text-white font-semibold py-3 px-6 rounded-lg transition-colors"
            >
              新しい音声を処理する
            </button>
          </div>
        )}

        {job && job.status === 'completed' && job.result && (
          <div className="bg-white rounded-lg shadow-lg p-8">
            <div className="flex items-center gap-3 mb-6">
              <CheckCircle2 className="text-green-500" size={32} />
              <h2 className="text-2xl font-bold text-gray-900">完了しました！</h2>
            </div>

            {job.result.audio_url && (
              <div className="mb-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-3 flex items-center gap-2">
                  <PlayCircle size={20} />
                  音声プレーヤー
                </h3>
                <audio controls className="w-full">
                  <source src={job.result.audio_url} type="audio/mpeg" />
                  お使いのブラウザは音声プレーヤーをサポートしていません。
                </audio>
              </div>
            )}

            <div className="flex gap-4 mb-6">
              {job.result.audio_url && (
                <a
                  href={job.result.audio_url}
                  download
                  className="flex-1 bg-blue-600 hover:bg-blue-700 text-white font-semibold py-3 px-6 rounded-lg transition-colors flex items-center justify-center gap-2"
                >
                  <Download size={20} />
                  音声をダウンロード
                </a>
              )}
              {job.result.transcript_url && (
                <a
                  href={job.result.transcript_url}
                  download
                  className="flex-1 bg-green-600 hover:bg-green-700 text-white font-semibold py-3 px-6 rounded-lg transition-colors flex items-center justify-center gap-2"
                >
                  <FileText size={20} />
                  テキストをダウンロード
                </a>
              )}
            </div>

            <div className="border-t pt-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
                  <FileText size={20} />
                  文字起こし結果
                </h3>
                <button
                  onClick={handleCopyTranscript}
                  className={`flex items-center gap-2 px-4 py-2 rounded-lg font-semibold transition-colors ${
                    copied
                      ? 'bg-green-100 text-green-700'
                      : 'bg-gray-100 hover:bg-gray-200 text-gray-700'
                  }`}
                >
                  <Copy size={18} />
                  {copied ? 'コピーしました！' : 'コピー'}
                </button>
              </div>
              <div className="bg-gray-50 rounded-lg p-6 max-h-96 overflow-y-auto">
                {job.result.transcript && job.result.transcript.length > 0 ? (
                  <div className="space-y-3">
                    {job.result.transcript.map((segment, idx) => (
                      <div key={idx} className="text-sm">
                        <span className="text-blue-600 font-mono mr-3">
                          [{segment.timestamp}]
                        </span>
                        <span className="text-gray-800">{segment.text}</span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-gray-500">文字起こしデータがありません</p>
                )}
              </div>

              {/* 要約・タスク抽出ボタン */}
              <div className="mt-4 flex gap-3">
                <button
                  onClick={handleGenerateSummary}
                  disabled={isGeneratingSummary}
                  className="flex-1 bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-700 hover:to-indigo-700 disabled:from-gray-400 disabled:to-gray-400 text-white font-semibold py-3 px-6 rounded-lg transition-all flex items-center justify-center gap-2 shadow-md"
                >
                  {isGeneratingSummary ? (
                    <>
                      <Loader2 className="animate-spin" size={20} />
                      要約生成中...
                    </>
                  ) : (
                    <>
                      <Sparkles size={20} />
                      AIで要約
                    </>
                  )}
                </button>
                <button
                  onClick={handleGenerateTasks}
                  disabled={isGeneratingTasks}
                  className="flex-1 bg-gradient-to-r from-green-600 to-teal-600 hover:from-green-700 hover:to-teal-700 disabled:from-gray-400 disabled:to-gray-400 text-white font-semibold py-3 px-6 rounded-lg transition-all flex items-center justify-center gap-2 shadow-md"
                >
                  {isGeneratingTasks ? (
                    <>
                      <Loader2 className="animate-spin" size={20} />
                      タスク抽出中...
                    </>
                  ) : (
                    <>
                      <ListChecks size={20} />
                      タスク抽出
                    </>
                  )}
                </button>
              </div>

              {/* 要約結果 */}
              {summary && (
                <div className="mt-6 bg-gradient-to-br from-purple-50 to-indigo-50 rounded-lg p-6 border-2 border-purple-200">
                  <h4 className="text-lg font-semibold text-gray-900 mb-3 flex items-center gap-2">
                    <Sparkles className="text-purple-600" size={20} />
                    AI要約
                  </h4>
                  <div className="prose prose-sm max-w-none text-gray-800 whitespace-pre-wrap">
                    {summary}
                  </div>
                </div>
              )}

              {/* タスク抽出結果 */}
              {tasks && (
                <div className="mt-6 bg-gradient-to-br from-green-50 to-teal-50 rounded-lg p-6 border-2 border-green-200">
                  <h4 className="text-lg font-semibold text-gray-900 mb-3 flex items-center gap-2">
                    <ListChecks className="text-green-600" size={20} />
                    アクションアイテム
                  </h4>
                  <div className="prose prose-sm max-w-none text-gray-800 whitespace-pre-wrap">
                    {tasks}
                  </div>
                </div>
              )}

              {job.result.metadata && (
                <div className="mt-4 text-sm text-gray-600">
                  {job.result.metadata.duration && (
                    <p>時間: {Math.floor(job.result.metadata.duration / 60)}分</p>
                  )}
                  {job.result.metadata.language && (
                    <p>言語: {job.result.metadata.language}</p>
                  )}
                </div>
              )}
            </div>

            <button
              onClick={handleReset}
              className="w-full mt-6 bg-gray-600 hover:bg-gray-700 text-white font-semibold py-3 px-6 rounded-lg transition-colors"
            >
              新しい音声を処理する
            </button>
          </div>
        )}
      </div>
    </main>
  )
}
