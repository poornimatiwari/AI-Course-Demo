import test from 'node:test'
import assert from 'node:assert/strict'
import { loadFaqs } from '../src/loadFaqs.js'
import { getReply } from '../src/demoData.js'

// A stand-in for Supabase, so the test needs no internet or key.
function fakeClient(result) {
  const query = { select: () => query, eq: () => query, order: async () => result }
  return { from: () => query }
}

const rows = [{ id: 1, question: 'How do I return an item?', answer: 'From the database.' }]

test('uses the rows that come back', async () => {
  assert.deepEqual(await loadFaqs(fakeClient({ data: rows, error: null })), rows)
})

test('falls back to local data when not set up, empty or failing', async () => {
  assert.equal(await loadFaqs(null), null)
  assert.equal(await loadFaqs(fakeClient({ data: [], error: null })), null)
  assert.equal(await loadFaqs(fakeClient({ data: null, error: { message: 'test error' } })), null)
})

test('the chat answers from the loaded rows', () => {
  assert.equal(getReply('I want a refund', rows), 'From the database.')
})
