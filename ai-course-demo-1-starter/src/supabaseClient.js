import { createClient } from '@supabase/supabase-js'

// These come from .env.local. Use only the Project URL and the PUBLISHABLE key:
// every VITE_ value is visible to website visitors.
const url = import.meta.env.VITE_SUPABASE_URL
const publishableKey = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY

// Stays null until both values are set, and the site uses local demo data.
export const supabase = url && publishableKey ? createClient(url, publishableKey) : null
