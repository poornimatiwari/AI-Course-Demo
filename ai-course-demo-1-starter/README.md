# Sahaay: customer-support demo

A small React + Vite page for a classroom demo. All data is fictional.
There is no live AI or login. Supabase is optional.

## Run it

You need Node.js installed. In a terminal, from this folder:

    npm install
    npm run dev

Open the address it prints (usually http://localhost:5173).
Press Ctrl+C in the terminal to stop the site.

## Check it

    npm run lint    # looks for common code mistakes
    npm test        # checks the FAQ replies
    npm run build   # makes the production files in dist/

## Where things are

- `src/demoData.js`: the FAQs and pre-written replies (edit these first)
- `src/App.jsx`: the page
- `src/App.css`, `src/index.css`: the styling
- `test/demoData.test.js`: the automated test

## Connect to Supabase (optional)

1. In Supabase, run the file in `supabase/migrations/` in the SQL Editor.
2. Run `cp -n .env.example .env.local`
3. In `.env.local`, paste your **publishable** key (starts with `sb_publishable_`).
4. Refresh the page. It should say "Loaded from Supabase".

Never put the database password or a secret / service_role key in this project.
`.env.local` is ignored by git.
