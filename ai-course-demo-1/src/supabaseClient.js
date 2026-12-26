import { createClient } from '@supabase/supabase-js'

// Publishable key only: safe for the browser because RLS limits what it can read.
export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY,
)
