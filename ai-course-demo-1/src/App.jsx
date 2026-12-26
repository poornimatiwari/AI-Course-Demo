import { useEffect, useState } from 'react'
import { faqs as fallbackFaqs, getReply } from './data.js'
import { supabase } from './supabaseClient.js'

export default function App() {
  const [messages, setMessages] = useState([
    { from: 'bot', text: 'Hi, I\'m Sahaay! Ask me a question or tap an FAQ card.' },
  ])
  const [input, setInput] = useState('')
  const [faqs, setFaqs] = useState(fallbackFaqs)

  useEffect(() => {
    supabase
      .from('faq_entries')
      .select('id, question, answer')
      .eq('is_published', true)
      .order('created_at')
      .then(({ data, error }) => {
        if (!error && data?.length) setFaqs(data)
      })
  }, [])

  function send(text) {
    const trimmed = text.trim()
    if (!trimmed) return
    setMessages((m) => [
      ...m,
      { from: 'user', text: trimmed },
      { from: 'bot', text: getReply(trimmed) },
    ])
    setInput('')
  }

  return (
    <main className="page">
      <header className="hero">
        <span className="badge">Demo data – all content is fictional</span>
        <h1>Sahaay</h1>
        <p>Friendly customer support, made simple. (Practice demo only.)</p>
      </header>

      <section>
        <h2>Common questions</h2>
        <div className="cards">
          {faqs.map((f) => (
            <button key={f.id} className="card" onClick={() => send(f.question)}>
              <strong>{f.question}</strong>
              <span>{f.answer}</span>
            </button>
          ))}
        </div>
      </section>

      <section>
        <h2>Chat with Sahaay</h2>
        <div className="chat" aria-live="polite">
          {messages.map((m, i) => (
            <div key={i} className={`msg ${m.from}`}>
              {m.text}
            </div>
          ))}
        </div>
        <form
          className="composer"
          onSubmit={(e) => {
            e.preventDefault()
            send(input)
          }}
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Type your message…"
            aria-label="Message"
          />
          <button type="submit">Send</button>
        </form>
      </section>
    </main>
  )
}
