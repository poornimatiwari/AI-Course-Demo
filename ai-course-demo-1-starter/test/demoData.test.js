import test from 'node:test'
import assert from 'node:assert/strict'
import { faqs, getReply } from '../src/demoData.js'

test('there are three sample FAQs', () => {
  assert.equal(faqs.length, 3)
})

test('each FAQ question gets its own answer', () => {
  for (const faq of faqs) {
    assert.equal(getReply(faq.question), faq.answer)
  }
})

test('typed words find the matching answer, ignoring capitals', () => {
  const returns = faqs.find((faq) => faq.id === 'return')
  assert.equal(getReply('I want a REFUND'), returns.answer)
})

test('an unknown message gets the fallback reply', () => {
  assert.match(getReply('hello'), /This is a demo/)
})
