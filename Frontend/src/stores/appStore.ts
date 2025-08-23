import React from 'react'
import { create } from 'zustand'
import { persist, createJSONStorage } from 'zustand/middleware'

// UI主题类型
export type Theme = 'light' | 'dark' | 'system'

// 用户偏好设置
export interface UserPreferences {
  theme: Theme
  language: 'zh' | 'en'
  autoSave: boolean
  notifications: {
    email: boolean
    browser: boolean
    marketing: boolean
  }
}

// 上传状态
export interface UploadState {
  resumeFile: File | null
  jobDescriptionFile: File | null
  jobDescriptionText: string
  uploadProgress: {
    resume: number
    jobDescription: number
  }
  isUploading: boolean
}

// 应用状态接口
export interface AppState {
  // 用户偏好
  preferences: UserPreferences
  
  // UI状态
  ui: {
    sidebarOpen: boolean
    currentTheme: Theme
    isOnline: boolean
    lastActivity: number
  }
  
  // 上传状态
  upload: UploadState
  
  // 当前用户
  user: {
    id: string
    name?: string
    email?: string
  }
  
  // 错误状态
  errors: {
    global: string | null
    upload: string | null
    api: string | null
  }
  
  // 操作方法
  actions: {
    // 偏好设置
    updatePreferences: (preferences: Partial<UserPreferences>) => void
    setTheme: (theme: Theme) => void
    setLanguage: (language: 'zh' | 'en') => void
    
    // UI操作
    toggleSidebar: () => void
    setOnlineStatus: (isOnline: boolean) => void
    updateLastActivity: () => void
    
    // 上传操作
    setResumeFile: (file: File | null) => void
    setJobDescriptionFile: (file: File | null) => void
    setJobDescriptionText: (text: string) => void
    updateUploadProgress: (type: 'resume' | 'jobDescription', progress: number) => void
    setUploading: (isUploading: boolean) => void
    clearUpload: () => void
    
    // 用户操作
    setUser: (user: Partial<AppState['user']>) => void
    clearUser: () => void
    
    // 错误处理
    setError: (type: keyof AppState['errors'], error: string | null) => void
    clearErrors: () => void
    clearError: (type: keyof AppState['errors']) => void
    
    // 重置操作
    reset: () => void
  }
}

// 默认偏好设置
const defaultPreferences: UserPreferences = {
  theme: 'system',
  language: 'zh',
  autoSave: true,
  notifications: {
    email: true,
    browser: true,
    marketing: false
  }
}

// 默认上传状态
const defaultUploadState: UploadState = {
  resumeFile: null,
  jobDescriptionFile: null,
  jobDescriptionText: '',
  uploadProgress: {
    resume: 0,
    jobDescription: 0
  },
  isUploading: false
}

// 创建store
export const useAppStore = create<AppState>()(
  persist(
    (set, get) => ({
      // 初始状态
      preferences: defaultPreferences,
      
      ui: {
        sidebarOpen: false,
        currentTheme: 'light',
        isOnline: true,
        lastActivity: Date.now()
      },
      
      upload: defaultUploadState,
      
      user: {
        id: 'default_user'
      },
      
      errors: {
        global: null,
        upload: null,
        api: null
      },
      
      // 操作方法
      actions: {
        // 偏好设置操作
        updatePreferences: (preferences) => {
          set((state) => ({
            preferences: { ...state.preferences, ...preferences }
          }))
        },
        
        setTheme: (theme) => {
          set((state) => ({
            preferences: { ...state.preferences, theme },
            ui: { ...state.ui, currentTheme: theme === 'system' ? 'light' : theme }
          }))
        },
        
        setLanguage: (language) => {
          set((state) => ({
            preferences: { ...state.preferences, language }
          }))
        },
        
        // UI操作
        toggleSidebar: () => {
          set((state) => ({
            ui: { ...state.ui, sidebarOpen: !state.ui.sidebarOpen }
          }))
        },
        
        setOnlineStatus: (isOnline) => {
          set((state) => ({
            ui: { ...state.ui, isOnline }
          }))
        },
        
        updateLastActivity: () => {
          set((state) => ({
            ui: { ...state.ui, lastActivity: Date.now() }
          }))
        },
        
        // 上传操作
        setResumeFile: (file) => {
          set((state) => ({
            upload: { 
              ...state.upload, 
              resumeFile: file,
              uploadProgress: { ...state.upload.uploadProgress, resume: 0 }
            }
          }))
        },
        
        setJobDescriptionFile: (file) => {
          set((state) => ({
            upload: { 
              ...state.upload, 
              jobDescriptionFile: file,
              uploadProgress: { ...state.upload.uploadProgress, jobDescription: 0 }
            }
          }))
        },
        
        setJobDescriptionText: (text) => {
          set((state) => ({
            upload: { ...state.upload, jobDescriptionText: text }
          }))
        },
        
        updateUploadProgress: (type, progress) => {
          set((state) => ({
            upload: {
              ...state.upload,
              uploadProgress: { ...state.upload.uploadProgress, [type]: progress }
            }
          }))
        },
        
        setUploading: (isUploading) => {
          set((state) => ({
            upload: { ...state.upload, isUploading }
          }))
        },
        
        clearUpload: () => {
          set((state) => ({
            upload: defaultUploadState
          }))
        },
        
        // 用户操作
        setUser: (user) => {
          set((state) => ({
            user: { ...state.user, ...user }
          }))
        },
        
        clearUser: () => {
          set((state) => ({
            user: { id: 'default_user' }
          }))
        },
        
        // 错误处理
        setError: (type, error) => {
          set((state) => ({
            errors: { ...state.errors, [type]: error }
          }))
        },
        
        clearErrors: () => {
          set((state) => ({
            errors: { global: null, upload: null, api: null }
          }))
        },
        
        clearError: (type) => {
          set((state) => ({
            errors: { ...state.errors, [type]: null }
          }))
        },
        
        // 重置操作
        reset: () => {
          set({
            preferences: defaultPreferences,
            ui: {
              sidebarOpen: false,
              currentTheme: 'light',
              isOnline: true,
              lastActivity: Date.now()
            },
            upload: defaultUploadState,
            user: { id: 'default_user' },
            errors: { global: null, upload: null, api: null }
          })
        }
      }
    }),
    {
      name: 'resume-ai-app-store',
      storage: createJSONStorage(() => localStorage),
      // 只持久化偏好设置和用户信息，不持久化临时状态
      partialize: (state) => ({
        preferences: state.preferences,
        user: state.user
      }),
    }
  )
)

// 便捷hooks
export const usePreferences = () => useAppStore(state => state.preferences)
export const useUI = () => useAppStore(state => state.ui)
export const useUpload = () => useAppStore(state => state.upload)
export const useUser = () => useAppStore(state => state.user)
export const useErrors = () => useAppStore(state => state.errors)
export const useActions = () => useAppStore(state => state.actions)

// 主题检测hook
export const useTheme = () => {
  const theme = useAppStore(state => state.preferences.theme)
  const currentTheme = useAppStore(state => state.ui.currentTheme)
  const setTheme = useAppStore(state => state.actions.setTheme)
  
  React.useEffect(() => {
    if (theme === 'system') {
      const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)')
      const handleChange = (e: MediaQueryListEvent) => {
        setTheme(e.matches ? 'dark' : 'light')
      }
      
      mediaQuery.addEventListener('change', handleChange)
      // 初始设置
      setTheme(mediaQuery.matches ? 'dark' : 'light')
      
      return () => mediaQuery.removeEventListener('change', handleChange)
    }
  }, [theme, setTheme])
  
  return currentTheme
}

// 在线状态检测hook
export const useOnlineStatus = () => {
  const setOnlineStatus = useActions().setOnlineStatus
  const isOnline = useUI().isOnline
  
  React.useEffect(() => {
    const handleOnline = () => setOnlineStatus(true)
    const handleOffline = () => setOnlineStatus(false)
    
    window.addEventListener('online', handleOnline)
    window.addEventListener('offline', handleOffline)
    
    return () => {
      window.removeEventListener('online', handleOnline)
      window.removeEventListener('offline', handleOffline)
    }
  }, [setOnlineStatus])
  
  return isOnline
}

// 活动时间更新hook
export const useActivityTracker = () => {
  const updateLastActivity = useActions().updateLastActivity
  
  React.useEffect(() => {
    const events = ['mousedown', 'mousemove', 'keypress', 'scroll', 'touchstart']
    
    const resetTimer = () => {
      updateLastActivity()
    }
    
    events.forEach(event => {
      document.addEventListener(event, resetTimer, true)
    })
    
    return () => {
      events.forEach(event => {
        document.removeEventListener(event, resetTimer, true)
      })
    }
  }, [updateLastActivity])
}