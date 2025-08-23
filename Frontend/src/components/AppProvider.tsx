import React from 'react'
import { useTheme, useOnlineStatus, useActivityTracker } from '../stores'

interface AppProviderProps {
  children: React.ReactNode
}

export const AppProvider: React.FC<AppProviderProps> = ({ children }) => {
  // 激活全局hooks
  useTheme()
  useOnlineStatus() 
  useActivityTracker()

  return <>{children}</>
}