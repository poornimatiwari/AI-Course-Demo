import { useEffect, useState } from 'react'
import { faqs as localFaqs, greeting, getReply } from './demoData.js'
import { loadFaqs } from './loadFaqs.js'
import { supabase } from './supabaseClient.js'
import './App.css'

function App() {
  const [messages, setMessages] = useState([{ from: 'bot', text: greeting }])
  const [draft, setDraft] = useState('')
  const [remoteFaqs, setRemoteFaqs] = useState(null)
  const faqs = remoteFaqs ?? localFaqs

  useEffect(() => {
    loadFaqs(supabase).then(setRemoteFaqs)
  }, [])

  function ask(text) {
    const question = text.trim()
    if (!question) return
    setMessages((current) => [
      ...current,
      { from: 'user', text: question },
      { from: 'bot', text: getReply(question, faqs) },
    ])
  }

  function handleSubmit(event) {
    event.preventDefault()
    ask(draft)
    setDraft('')
  }

  return (
    <main>
      <header>
        <span className="badge">Demo data</span>
        <h1>Sahaay</h1>
        <p>Friendly help for your orders. Everything on this page is fictional.</p>
      </header>

      <section aria-labelledby="faq-title">
        <h2 id="faq-title">Common questions</h2>
        <p className="source">{remoteFaqs ? 'Loaded from Supabase' : 'Local demo data'}</p>
        <div className="cards">
          {faqs.map((faq) => (
            <button key={faq.id} type="button" className="card" onClick={() => ask(faq.question)}>
              {faq.question}
            </button>
          ))}
        </div>
      </section>

      <section className="chat" aria-labelledby="chat-title">
        <h2 id="chat-title">Chat (pre-written replies, not AI)</h2>
        <ul aria-live="polite">
          {messages.map((message, index) => (
            <li key={index} className={message.from}>
              {message.text}
            </li>
          ))}
        </ul>
        <form onSubmit={handleSubmit}>
          <input
            aria-label="Your message"
            placeholder="Type your question"
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
          />
          <button type="submit">Send</button>
        </form>
      </section>
    </main>
  )
}

export default App
