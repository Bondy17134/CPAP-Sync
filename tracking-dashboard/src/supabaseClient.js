import {createClient} from "@supabase/supabase-js";

const supabaseUrl = "https://eddkursiymvbdzmtxyuf.supabase.co";
const supabaseKey = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImVkZGt1cnNpeW12YmR6bXR4eXVmIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NjUzMTE5NjIsImV4cCI6MjA4MDg4Nzk2Mn0._5nKg8Q65Lxc7v5QbCZ4hTzo2EdqBVmYnCO4JKXf-zo";

export const supabase = createClient(supabaseUrl, supabaseKey);