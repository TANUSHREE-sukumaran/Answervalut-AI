
import { useState, useEffect } from 'react'
import {
  FileText,
  Plus,
  Send,
  MessageSquare,
  Upload,
  Loader2
} from 'lucide-react'

function App() {
  const [question, setQuestion] = useState('')
  const [selectedFile, setSelectedFile] = useState(null)
  const [documentId, setDocumentId] = useState('')
  const [uploading, setUploading] = useState(false)
  const [asking, setAsking] = useState(false)
  const [uploadStatus, setUploadStatus] = useState('')
  const [error, setError] = useState('')
  const [messages, setMessages] = useState([])

  const [threadId, setThreadId] = useState(() => crypto.randomUUID())
  const [chats, setChats] = useState([])
  const [activeChat, setActiveChat] = useState(null)

  // Load all saved chats
  async function loadChats() {
    try {
      const response = await fetch('http://127.0.0.1:8000/chats')

      if (!response.ok) {
        throw new Error('Unable to load chat history.')
      }

      const data = await response.json()
      setChats(data.chats)
    } catch (err) {
      setError(err.message)
    }
  }

  // Load chats when the app opens
  useEffect(() => {
    loadChats()
  }, [])

  // Start a new chat
  function handleNewChat() {
    setThreadId(crypto.randomUUID())
    setActiveChat(null)
    setMessages([])
    setQuestion('')
    setSelectedFile(null)
    setDocumentId('')
    setUploadStatus('')
    setError('')
  }

  // Upload PDF
  async function handleUpload() {
    if (!selectedFile) {
      setUploadStatus('Please select a PDF first.')
      return
    }

    const formData = new FormData()
    formData.append('file', selectedFile)
    formData.append('thread_id', threadId)

    try {
      setUploading(true)
      setError('')
      setUploadStatus('Uploading and processing your PDF...')

      const response = await fetch('http://127.0.0.1:8000/upload', {
        method: 'POST',
        body: formData
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'PDF upload failed.')
      }

      setDocumentId(data.document_id)
      setActiveChat(threadId)
      setMessages([])

      await loadChats()

      setUploadStatus(
        `PDF uploaded successfully! ${data.pages_extracted} pages and ${data.total_chunks} chunks processed.`
      )
    } catch (err) {
      setUploadStatus(`Error: ${err.message}`)
    } finally {
      setUploading(false)
    }
  }

  // Open an existing chat
  async function handleOpenChat(chat) {
    try {
      setError('')
      setActiveChat(chat.thread_id)
      setThreadId(chat.thread_id)
      setDocumentId(chat.document_id)
      setSelectedFile(null)
      setQuestion('')
      setUploadStatus('')

      const response = await fetch(
        `http://127.0.0.1:8000/chats/${encodeURIComponent(chat.thread_id)}/messages`
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Unable to load conversation.')
      }

      setMessages(
        data.messages.map((message) => ({
          role: message.role,
          content: message.content
        }))
      )
    } catch (err) {
      setError(err.message)
    }
  }

  // Send question to FastAPI
  async function handleAsk(event) {
    event.preventDefault()

    const currentQuestion = question.trim()

    if (!currentQuestion || !documentId || asking) return

    try {
      setAsking(true)
      setError('')

      const response = await fetch('http://127.0.0.1:8000/ask', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          question: currentQuestion,
          document_id: documentId,
          thread_id: threadId
        })
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Unable to get an answer.')
      }

      setMessages((previousMessages) => [
        ...previousMessages,
        { role: 'user', content: currentQuestion },
        { role: 'assistant', content: data.answer }
      ])

      setQuestion('')
    } catch (err) {
      setError(err.message)
    } finally {
      setAsking(false)
    }
  }

  return (
    <div className="flex h-screen bg-[#F7F8F5] text-[#514348]">

      {/* Sidebar */}
      <aside className="w-64 bg-[#F0E6E7] border-r border-[#E8DADC] p-5 overflow-y-auto shrink-0">

        <h1 className="text-xl font-bold text-[#9B727B] mb-8">
          🤖AnswerVault✨
        </h1>

        <button
          type="button"
          onClick={handleNewChat}
          className="flex items-center gap-2 w-full bg-[#D9A6AD] hover:bg-[#C88F98] text-white p-3 rounded-lg transition"
        >
          <Plus size={18} />
          New Chat
        </button>

        <div className="mt-8">

          <p className="text-[#A68D92] text-xs font-semibold mb-4">
            YOUR CHATS
          </p>

          <div className="space-y-2">

            {chats.map((chat) => (
              <button
                key={chat.thread_id}
                type="button"
                onClick={() => handleOpenChat(chat)}
                className={`flex items-center gap-2 w-full text-left p-3 rounded-lg transition ${
                  activeChat === chat.thread_id
                    ? 'bg-[#F7F8F5] text-[#9B727B]'
                    : 'text-[#755D63] hover:bg-[#F7F8F5]'
                }`}
              >
                <MessageSquare size={17} className="shrink-0" />

                <span className="truncate text-sm">
                  {chat.filename}
                </span>
              </button>
            ))}

            {chats.length === 0 && (
              <p className="text-xs text-[#A68D92] p-2">
                No chats yet.
              </p>
            )}

          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 flex flex-col min-w-0">

        <header className="h-16 bg-white border-b border-[#E8DADC] flex items-center px-6 shrink-0">

          <h2 className="font-semibold text-[#514348]">
            Document Assistant
          </h2>

        </header>

        {/* Chat Area */}
        <section className="flex-1 overflow-y-auto p-6">

          {messages.length === 0 && (
            <div className="flex flex-col items-center pt-8">

              <div className="text-center mb-8">

                <div className="bg-[#F0E6E7] w-16 h-16 rounded-2xl flex items-center justify-center mx-auto mb-4">
                  <FileText size={32} className="text-[#9B727B]" />
                </div>

                <h2 className="text-2xl font-bold text-[#514348] mb-2">
                  Chat with your PDF
                </h2>

                <p className="text-[#A68D92]">
                  Upload a document and ask questions about its content.
                </p>

              </div>

              {/* PDF Upload */}
              <div className="bg-white border-2 border-dashed border-[#E2CDD1] hover:border-[#C99DA5] rounded-xl p-8 text-center w-full max-w-xl transition">

                <FileText size={32} className="mx-auto text-[#9B727B] mb-3" />

                <p className="font-medium text-[#514348] mb-2">
                  Upload your PDF
                </p>

                <p className="text-[#A68D92] text-sm mb-5">
                  Select a PDF document to begin
                </p>

                <label
                  htmlFor="pdf-upload"
                  className="inline-flex items-center gap-2 cursor-pointer bg-[#F0E6E7] hover:bg-[#E8DADC] text-[#9B727B] px-5 py-3 rounded-lg transition"
                >
                  <FileText size={18} />
                  Choose PDF
                </label>

                <input
                  id="pdf-upload"
                  type="file"
                  accept=".pdf,application/pdf"
                  className="hidden"
                  onChange={(e) => {
                    setSelectedFile(e.target.files?.[0] || null)
                    setDocumentId('')
                    setUploadStatus('')
                    setMessages([])
                    setActiveChat(null)
                    setError('')
                  }}
                />

                {selectedFile && (
                  <p className="text-sm text-[#755D63] mt-4">
                    Selected: {selectedFile.name}
                  </p>
                )}

                <button
                  type="button"
                  onClick={handleUpload}
                  disabled={!selectedFile || uploading}
                  className="flex items-center justify-center gap-2 mx-auto mt-5 bg-[#D9A6AD] hover:bg-[#C88F98] disabled:opacity-50 disabled:cursor-not-allowed text-white px-5 py-3 rounded-lg transition"
                >
                  {uploading
                    ? <Loader2 size={18} className="animate-spin" />
                    : <Upload size={18} />
                  }

                  {uploading ? 'Uploading...' : 'Upload PDF'}
                </button>

                {uploadStatus && (
                  <p className="text-sm mt-4 text-[#9B727B]">
                    {uploadStatus}
                  </p>
                )}

                {documentId && (
                  <p className="text-xs text-[#A68D92] mt-2 break-all">
                    Document ID: {documentId}
                  </p>
                )}

              </div>
            </div>
          )}

          {/* Conversation Messages */}
          <div className="max-w-3xl mx-auto mt-8 space-y-5">

            {messages.map((message, index) => (
              <div
                key={index}
                className={`p-4 rounded-xl whitespace-pre-wrap ${
                  message.role === 'user'
                    ? 'bg-[#F0E6E7] ml-12'
                    : 'bg-white border border-[#E8DADC] mr-12'
                }`}
              >

                <p className="text-xs font-semibold text-[#9B727B] mb-2">
                  {message.role === 'user' ? 'You' : 'Assistant'}
                </p>

                <p className="text-sm leading-7">
                  {message.content}
                </p>

              </div>
            ))}

            {asking && (
              <div className="bg-white border border-[#E8DADC] p-4 rounded-xl mr-12 flex items-center gap-2 text-[#9B727B]">
                <Loader2 size={18} className="animate-spin" />
                Generating answer...
              </div>
            )}

            {error && (
              <p className="text-sm text-red-600 text-center">
                {error}
              </p>
            )}

          </div>

        </section>

        {/* Question Input */}
        <footer className="p-5 bg-white border-t border-[#E8DADC] shrink-0">

          <form
            onSubmit={handleAsk}
            className="max-w-3xl mx-auto flex items-center gap-3 bg-[#F7F8F5] border border-[#E8DADC] rounded-xl p-3 focus-within:border-[#C99DA5]"
          >

            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder={
                documentId
                  ? 'Ask a question about your PDF...'
                  : 'Upload a PDF before asking a question'
              }
              disabled={!documentId || asking}
              className="flex-1 bg-transparent outline-none text-[#514348] placeholder-[#B5A3A7] disabled:opacity-60"
            />

            <button
              type="submit"
              disabled={!documentId || !question.trim() || asking}
              className="bg-[#D9A6AD] hover:bg-[#C88F98] disabled:opacity-50 disabled:cursor-not-allowed text-white p-3 rounded-lg transition"
            >
              <Send size={18} />
            </button>

          </form>
        </footer>

      </main>
    </div>
  )
}

export default App
