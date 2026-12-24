export interface UserPreference {
  id: number;
  user_id: number;
  preferred_style: string;
  temperature_sensitivity: string;
  occasion: string;
  preferences: Record<string, unknown>;
}

export interface User {
  id: number;
  name: string;
  email: string;
  avatar_url?: string | null;
  city: string;
  district: string;
  latitude: number;
  longitude: number;
  location_permission: boolean;
  timezone: string;
  notification_time: string;
  notification_enabled: boolean;
  onboarding_completed: boolean;
  is_guest: boolean;
  created_at: string;
  preferences?: UserPreference | null;
}

export interface ClothingItem {
  id: number;
  user_id: number;
  name: string;
  category: string;
  subcategory: string;
  color: string;
  season: string;
  fabric: string;
  thickness: string;
  warmth_level: number;
  rain_resistant: boolean;
  wind_resistance?: string | null;
  style: string;
  image_url?: string | null;
  favorite: boolean;
  active: boolean;
  created_at: string;
}

export interface HourlyForecastItem {
  time: string;
  hour: string;
  temperature: number;
  feels_like: number;
  precipitation_probability: number;
  precipitation: number;
  wind_speed: number;
  humidity: number;
  weather_code: number;
  condition_label: string;
}

export interface WeatherSummary {
  city: string;
  date: string;
  temperature: number;
  feels_like: number;
  temp_min: number;
  temp_max: number;
  humidity: number;
  wind_speed: number;
  precipitation_probability: number;
  precipitation: number;
  weather_code: number;
  condition_label: string;
  sunrise: string;
  sunset: string;
  hourly: HourlyForecastItem[];
  morning_temp: number;
  noon_temp: number;
  evening_temp: number;
  is_cached_fallback: boolean;
  fallback_notice?: string | null;
  day_advice: string;
}

export interface OutfitItem {
  id: number;
  role: string;
  clothing_item: ClothingItem;
}

export interface OutfitFeedback {
  id: number;
  user_id: number;
  outfit_id: number;
  rating: string;
  feedback: string;
  created_at: string;
}

export interface Outfit {
  id: number;
  user_id: number;
  date: string;
  weather_data: WeatherSummary | Record<string, unknown>;
  outfit_score: number;
  explanation: string;
  hourly_advice: string;
  favorite: boolean;
  is_alternative: boolean;
  source: string;
  created_at: string;
  items: OutfitItem[];
  feedbacks: OutfitFeedback[];
  missing_categories: string[];
}

export interface OutfitGenerationResponse {
  outfit: Outfit | null;
  missing_categories: string[];
  message: string;
}

export interface NotificationItem {
  id: number;
  title: string;
  message: string;
  outfit_id?: number | null;
  is_read: boolean;
  channel: string;
  created_at: string;
}

export interface CitySearchResult {
  name: string;
  country: string;
  admin1: string;
  latitude: number;
  longitude: number;
  timezone: string;
}
