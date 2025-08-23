import { Routes, Route } from 'react-router-dom'
import { Layout, AppProvider } from './components'
import { Landing } from './pages/Landing'
import { Upload } from './pages/Upload'
import { Chat } from './pages/Chat'
import { Results } from './pages/Results'
import { Dashboard } from './pages/Dashboard'

function App() {
  return (
    <AppProvider>
      <Layout>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/upload" element={<Upload />} />
          <Route path="/chat/:threadId?" element={<Chat />} />
          <Route path="/results/:threadId" element={<Results />} />
          <Route path="/dashboard" element={<Dashboard />} />
        </Routes>
      </Layout>
    </AppProvider>
  )
}

export default App