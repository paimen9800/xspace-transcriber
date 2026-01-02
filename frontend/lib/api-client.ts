import axios from 'axios'

export interface TranscriptSegment {
  timestamp: string
  text: string
}

export interface JobMetadata {
  duration?: number
  file_size?: number
  language?: string
}

export interface JobResult {
  audio_url?: string
  transcript_url?: string
  transcript?: TranscriptSegment[]
  metadata?: JobMetadata
}

export interface Job {
  job_id: string
  status: 'queued' | 'downloading' | 'transcribing' | 'completed' | 'failed'
  progress: number
  current_step?: string
  estimated_time_remaining?: number
  created_at: string
  updated_at: string
  error_message?: string
  result?: JobResult
}

export interface JobCreateResponse {
  job_id: string
  status: string
  created_at: string
}

export interface PreviewResponse {
  url: string
  platform: string
  platform_icon: string
  title: string
  uploader?: string
  duration?: number
  duration_string?: string
  thumbnail?: string
  is_live: boolean
  supported: boolean
  error_message?: string
}

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || '/api'

export const apiClient = {
  async createJob(spaceUrl: string): Promise<JobCreateResponse> {
    const response = await axios.post(`${API_BASE_URL}/jobs`, {
      space_url: spaceUrl,
    })
    return response.data
  },

  async getJob(jobId: string): Promise<Job> {
    const response = await axios.get(`${API_BASE_URL}/jobs/${jobId}`)
    return response.data
  },

  async deleteJob(jobId: string): Promise<void> {
    await axios.delete(`${API_BASE_URL}/jobs/${jobId}`)
  },

  async previewUrl(url: string): Promise<PreviewResponse> {
    const response = await axios.post(`${API_BASE_URL}/preview`, { url })
    return response.data
  },
}
