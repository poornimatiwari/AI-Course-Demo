// Reads the published FAQs. Returns null if the local demo data should be used.
export async function loadFaqs(client) {
  if (!client) return null
  const { data, error } = await client
    .from('faq_entries')
    .select('id, question, answer')
    // The database rule already hides drafts; this just makes the intent clear.
    .eq('is_published', true)
    .order('created_at')
  if (error) {
    console.warn('Could not load FAQs from Supabase:', error.message)
    return null
  }
  return data.length ? data : null
}
