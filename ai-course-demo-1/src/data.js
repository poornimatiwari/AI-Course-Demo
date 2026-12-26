// All data here is fictional and for demonstration only.
export const faqs = [
  {
    id: 'track',
    question: 'How do I track my order?',
    answer:
      'Open "My Orders" and tap the demo order #DEMO-1001. You will see a pretend tracking timeline.',
  },
  {
    id: 'return',
    question: 'How do I return an item?',
    answer:
      'In this demo, returns are accepted within 30 days. Pick the item and choose "Start return".',
  },
  {
    id: 'address',
    question: 'Can I change my delivery address?',
    answer:
      'Yes, before an order ships. Go to "My Orders", select it, and edit the sample address.',
  },
]

const keywordReplies = [
  { words: ['track', 'order', 'where'], reply: faqs[0].answer },
  { words: ['return', 'refund', 'exchange'], reply: faqs[1].answer },
  { words: ['address', 'deliver', 'shipping'], reply: faqs[2].answer },
]

export function getReply(text) {
  const lower = text.toLowerCase()
  const match = keywordReplies.find((r) => r.words.some((w) => lower.includes(w)))
  return (
    match?.reply ??
    "Thanks for your message! This is a demo, so I only know about orders, returns and addresses."
  )
}
