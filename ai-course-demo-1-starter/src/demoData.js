// DEMO DATA ONLY. Everything here is made up for a classroom demo.

export const faqs = [
  {
    id: 'order',
    keywords: ['order', 'track', 'parcel'],
    question: 'Where is my order?',
    answer: 'Demo order #DEMO-1001 left our pretend warehouse and should arrive in 2 to 3 days.',
  },
  {
    id: 'return',
    keywords: ['return', 'refund', 'exchange'],
    question: 'How do I return an item?',
    answer: 'In this demo, returns are free within 30 days. Open "My Orders" and press "Return".',
  },
  {
    id: 'address',
    keywords: ['address', 'delivery', 'move'],
    question: 'Can I change my delivery address?',
    answer: 'Yes, until the order ships. Open "My Orders", then "Edit address".',
  },
]

export const greeting = 'Hi, I am the Sahaay demo bot. Ask a question or pick one of the cards.'

// Simple word matching: no AI, just a lookup.
// faqList is whichever FAQs are on screen: from Supabase, or the local ones above.
export function getReply(text, faqList = faqs) {
  const asked = text.trim().toLowerCase()
  const exact = faqList.find((faq) => faq.question.toLowerCase() === asked)
  if (exact) return exact.answer

  const topic = faqs.find((faq) => faq.keywords.some((keyword) => asked.includes(keyword)))
  const match =
    topic &&
    faqList.find((faq) =>
      topic.keywords.some((keyword) => faq.question.toLowerCase().includes(keyword)),
    )
  return match ? match.answer : 'This is a demo, so I only know the questions on the cards.'
}
