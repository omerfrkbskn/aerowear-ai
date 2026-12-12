export const CATEGORIES = [
  { id: "ust_giyim", label: "Üst Giyim" },
  { id: "alt_giyim", label: "Alt Giyim" },
  { id: "dis_giyim", label: "Dış Giyim" },
  { id: "ayakkabi", label: "Ayakkabı" },
  { id: "aksesuar", label: "Aksesuar" },
] as const;

export const SUBCATEGORIES: Record<string, string[]> = {
  ust_giyim: ["Tişört", "Gömlek", "Sweatshirt", "Kazak", "Hırka", "Hoodie", "Atlet"],
  alt_giyim: ["Jean", "Kumaş pantolon", "Eşofman", "Şort", "Kargo pantolon", "Etek"],
  dis_giyim: ["Mont", "Kaban", "Ceket", "Yağmurluk", "Trençkot", "Şişme yelek"],
  ayakkabi: ["Spor ayakkabı", "Bot", "Çizme", "Klasik ayakkabı", "Sandalet"],
  aksesuar: ["Şapka", "Bere", "Atkı", "Eldiven", "Çanta", "Gözlük"],
};

export const COLORS = [
  "Siyah",
  "Beyaz",
  "Gri",
  "Lacivert",
  "Mavi",
  "Bej",
  "Kahverengi",
  "Kırmızı",
  "Bordo",
  "Yeşil",
  "Haki",
  "Sarı",
  "Turuncu",
  "Mor",
  "Pembe",
];

export const SEASONS = [
  { id: "tüm_mevsimler", label: "Tüm Mevsimler" },
  { id: "ilkbahar", label: "İlkbahar" },
  { id: "yaz", label: "Yaz" },
  { id: "sonbahar", label: "Sonbahar" },
  { id: "kış", label: "Kış" },
];

export const FABRICS = ["Pamuk", "Yün", "Keten", "Denim", "Polyester", "Deri", "Kaşe", "Polar"];

export const THICKNESS_OPTIONS = [
  { id: "ince", label: "İnce" },
  { id: "orta", label: "Orta" },
  { id: "kalın", label: "Kalın" },
];

export const STYLES = [
  { id: "sportif", label: "Sportif" },
  { id: "günlük", label: "Günlük" },
  { id: "klasik", label: "Klasik" },
  { id: "sokak_stili", label: "Sokak Stili" },
  { id: "minimalist", label: "Minimalist" },
  { id: "şık", label: "Şık" },
  { id: "karışık", label: "Karışık" },
];

export const SENSITIVITIES = [
  { id: "cabuk_usurum", label: "Çabuk üşürüm", desc: "Serin havalarda ekstra katman önceliklenir" },
  { id: "normal", label: "Normal", desc: "Standart sıcaklık dengesi kullanılır" },
  { id: "cabuk_terlerim", label: "Çabuk terlerim", desc: "Daha nefes alan ve hafif parçalar seçilir" },
];

export const OCCASIONS = [
  { id: "günlük_yaşam", label: "Günlük Yaşam" },
  { id: "okul", label: "Okul" },
  { id: "iş", label: "İş" },
  { id: "özel_etkinlik", label: "Özel Etkinlik" },
  { id: "hepsi", label: "Hepsi" },
];

export const FEEDBACK_OPTIONS = [
  { id: "cok_begendim", label: "Çok beğendim" },
  { id: "uygundu", label: "Uygundu" },
  { id: "kismen_uygundu", label: "Kısmen uygundu" },
  { id: "begenmedim", label: "Beğenmedim" },
  { id: "havaya_uygun_degildi", label: "Hava koşullarına uygun değildi" },
];

export function getCategoryLabel(catId: string): string {
  return CATEGORIES.find((c) => c.id === catId)?.label || catId;
}

export function getColorSwatchHex(colorName: string): string {
  const map: Record<string, string> = {
    siyah: "#1F242B",
    beyaz: "#F9FAFB",
    gri: "#9CA3AF",
    lacivert: "#1A2B4C",
    mavi: "#3B82F6",
    bej: "#DFD3C3",
    kahverengi: "#78492A",
    kırmızı: "#DC2626",
    bordo: "#7F1D1D",
    yeşil: "#16A34A",
    haki: "#6B7042",
    sarı: "#EAB308",
    turuncu: "#EA580C",
    mor: "#7E22CE",
    pembe: "#EC4899",
  };
  return map[colorName.toLowerCase()] || "#CBD5E1";
}
