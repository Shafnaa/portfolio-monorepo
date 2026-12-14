const OPENAI_BASE_URL = import.meta.env.VITE_OPENAI_BASE_URL || "http://localhost:8080"
const OPENAI_API_KEY = import.meta.env.VITE_OPENAI_API_KEY || ""
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8080"

export { OPENAI_BASE_URL, OPENAI_API_KEY, API_BASE_URL }