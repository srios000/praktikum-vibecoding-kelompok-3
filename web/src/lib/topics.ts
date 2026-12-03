// A topic emoji per cluster, picked from its label and keywords with a fixed word list.
// It works the same with or without the LLM. A cluster that matches nothing gets no emoji.
import type { Cluster } from "./api";

type Topic = { emoji: string; name: string; words: string[] };

// Indonesian and English words. Order breaks ties: the topic listed first wins.
// A word of 4 letters or more also matches longer words that start with it (bank -> bankir).
const TOPICS: Topic[] = [
  {
    emoji: "⚽",
    name: "sport",
    words: [
      "olahraga", "sepak", "bola", "piala", "liga", "league", "klub", "club", "pemain", "player",
      "gol", "goal", "striker", "pelatih", "coach", "final", "juara", "champion", "stadion",
      "stadium", "turnamen", "tournament", "pertandingan", "laga", "match", "atlet", "athlete",
      "sport", "olimpiade", "olympic", "cup", "bulutangkis", "badminton", "basket", "timnas",
    ],
  },
  {
    emoji: "💰",
    name: "economy",
    words: [
      "ekonomi", "economy", "economic", "bank", "perbankan", "rupiah", "inflasi", "inflation",
      "ekspor", "export", "impor", "import", "harga", "price", "pasar", "market", "saham",
      "stock", "investasi", "invest", "bisnis", "business", "usaha", "umkm", "kredit", "credit",
      "pajak", "tax", "bunga", "interest", "perdagangan", "trade", "keuangan", "finance", "rate",
    ],
  },
  {
    emoji: "🏥",
    name: "health",
    words: [
      "kesehatan", "sehat", "health", "sakit", "hospital", "dokter", "doctor", "pasien",
      "patient", "penyakit", "disease", "dengue", "demam", "fever", "vaksin", "vaccine", "virus",
      "medis", "medical", "obat", "medicine", "gizi", "nutrition", "stunting", "klinik", "clinic",
    ],
  },
  {
    emoji: "🔒",
    name: "cyber security",
    words: [
      "kebocoran", "bocor", "breach", "leak", "peretas", "hacker", "hack", "siber", "cyber",
      "keamanan", "security", "password", "sandi", "data", "privasi", "privacy", "phishing",
      "malware", "ransomware",
    ],
  },
  {
    emoji: "🤖",
    name: "artificial intelligence",
    words: [
      "ai", "kecerdasan", "artificial", "intelligence", "model", "chatbot", "robot", "llm",
      "machine", "neural",
    ],
  },
  {
    emoji: "💻",
    name: "technology",
    words: [
      "teknologi", "technology", "tech", "startup", "aplikasi", "app", "digital", "internet",
      "software", "perangkat", "device", "gadget", "smartphone", "ponsel", "platform", "fitur",
      "feature", "komputer", "computer",
    ],
  },
  {
    emoji: "🌊",
    name: "disaster and weather",
    words: [
      "banjir", "flood", "gempa", "earthquake", "tsunami", "longsor", "landslide", "bencana",
      "disaster", "cuaca", "weather", "hujan", "badai", "storm", "kebakaran", "erupsi", "volcano",
      "evakuasi", "evacuation",
    ],
  },
  {
    emoji: "🌳",
    name: "environment",
    words: [
      "lingkungan", "environment", "mangrove", "hutan", "forest", "iklim", "climate", "emisi",
      "emission", "polusi", "pollution", "sampah", "waste", "konservasi", "conservation", "pohon",
      "tree", "satwa", "wildlife",
    ],
  },
  {
    emoji: "🏛️",
    name: "politics",
    words: [
      "politik", "politics", "political", "pemilu", "election", "presiden", "president",
      "menteri", "minister", "dpr", "parlemen", "parliament", "partai", "party", "kebijakan",
      "policy", "gubernur", "governor",
    ],
  },
  {
    emoji: "⚖️",
    name: "crime and law",
    words: [
      "polisi", "police", "kriminal", "crime", "korupsi", "corruption", "pengadilan", "court",
      "hakim", "judge", "jaksa", "prosecutor", "tersangka", "suspect", "penipuan", "fraud",
      "narkoba", "drug",
    ],
  },
  {
    emoji: "🎓",
    name: "education",
    words: [
      "pendidikan", "education", "sekolah", "school", "siswa", "student", "guru", "teacher",
      "universitas", "university", "kampus", "campus", "beasiswa", "scholarship",
    ],
  },
  {
    emoji: "🎬",
    name: "entertainment",
    words: [
      "film", "movie", "musik", "music", "konser", "concert", "artis", "aktor", "actor",
      "selebritas", "celebrity", "festival", "drama", "hiburan", "entertainment",
    ],
  },
  {
    emoji: "✈️",
    name: "transport",
    words: [
      "transportasi", "transport", "kereta", "train", "pesawat", "flight", "bandara", "airport",
      "jalan", "road", "mudik", "macet", "traffic", "bus", "mrt", "lrt",
    ],
  },
];

function matches(token: string, word: string): boolean {
  return token === word || (word.length >= 4 && token.startsWith(word));
}

/** The topic with the most matching words in the label and keywords, or null. */
export function clusterTopic(cluster: Pick<Cluster, "label" | "keywords">): Topic | null {
  const tokens = [cluster.label, ...cluster.keywords]
    .join(" ")
    .toLowerCase()
    .split(/[^\p{L}\p{N}]+/u)
    .filter(Boolean);
  let best: Topic | null = null;
  let bestScore = 0;
  for (const topic of TOPICS) {
    const score = tokens.filter((token) => topic.words.some((word) => matches(token, word))).length;
    if (score > bestScore) {
      best = topic;
      bestScore = score;
    }
  }
  return best;
}
