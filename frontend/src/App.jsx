import React, { useEffect, useRef, useState } from 'react'
import { apiAsk, apiHistory, apiStatus } from './api'
import './App.css'

function StatusBadge({ label, ok }) {
  return (
    <span className={`badge ${ok ? 'badge-ok' : 'badge-down'}`}>
      <span className="dot" />
      {label}
    </span>
  )
}

function Message({ role, text }) {
  return (
    <div className={`message ${role === 'user' ? 'message-user' : 'message-bot'}`}>
      <div className="bubble">{text}</div>
    </div>
  )
}

export default function App() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [status, setStatus] = useState(null)
  const [busy, setBusy] = useState(false)
  const listRef = useRef(null)

  const refreshStatus = () => {
    apiStatus()
      .then(setStatus)
      .catch(() => setStatus({ database: false, redis: false }))
  }

  useEffect(() => {
    refreshStatus()
    const timer = setInterval(refreshStatus, 10000)
    apiHistory()
      .then((items) =>
        setMessages(
          items.flatMap((d) => [
            { role: 'user', text: d.query },
            { role: 'bot', text: d.response },
          ])
        )
      )
      .catch(() => {})
    return () => clearInterval(timer)
  }, [])

  useEffect(() => {
    if (listRef.current) listRef.current.scrollTop = listRef.current.scrollHeight
  }, [messages])

  const send = async (e) => {
    e.preventDefault()
    const query = input.trim()
    if (!query || busy) return
    setBusy(true)
    setInput('')
    setMessages((m) => [...m, { role: 'user', text: query }])
    try {
      const reply = await apiAsk(query)
      setMessages((m) => [...m, { role: 'bot', text: reply.response }])
    } catch {
      setMessages((m) => [
        ...m,
        { role: 'bot', text: 'Ошибка: backend недоступен. Сервис деградировал.' },
      ])
    } finally {
      setBusy(false)
      refreshStatus()
    }
  }

  return (
    <div className="app">
      <header className="header">
        <h1>Умная колонка · демо-стенд</h1>
        <div className="statuses">
          <StatusBadge label="БД" ok={Boolean(status?.database)} />
          <StatusBadge label="Кэш" ok={Boolean(status?.redis)} />
          <StatusBadge label="API" ok={Boolean(status)} />
        </div>
      </header>

      <div className="chat" ref={listRef}>
        {messages.length === 0 && (
          <div className="empty">Скажите колонке что-нибудь — например: «который час?»</div>
        )}
        {messages.map((m, i) => (
          <Message key={i} role={m.role} text={m.text} />
        ))}
        {busy && <div className="message message-bot"><div className="bubble typing">…</div></div>}
      </div>

      <form className="composer" onSubmit={send}>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Введите сообщение…"
          disabled={busy}
        />
        <button type="submit" disabled={busy || !input.trim()}>
          Отправить
        </button>
      </form>
    </div>
  )
}
