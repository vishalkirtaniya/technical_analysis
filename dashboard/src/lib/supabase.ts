import { createClient } from "@supabase/supabase-js";

const url = process.env.SUPABASE_URL;
const key = process.env.SUPABASE_ANON_KEY;

if (!url || !key) {
  throw new Error("Set SUPABASE_URL and SUPABASE_ANON_KEY in .env.local");
}

export const supabase = createClient(url, key, { auth: { persistSession: false } });
