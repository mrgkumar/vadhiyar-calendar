import { z } from "zod";

export const panchangamProfileSchema = z.object({
  id: z.string().min(1),
  name: z.string().min(1),
  tradition: z.enum(["VAKYA", "DRIK"]),
  region: z.enum(["TAMIL", "KANNADA", "TELUGU", "MALAYALAM"]),
  timezone: z.string().min(1),
  latitude: z.number().min(-90).max(90),
  longitude: z.number().min(-180).max(180),
  solarMonthConvention: z.enum(["TAMIL_SOLAR", "LUNAR_AMANTA", "LUNAR_PURNIMANTA"]),
  sunriseSource: z.string().min(1),
  sourceVersion: z.string().min(1),
  language: z.enum(["ENGLISH", "TAMIL", "KANNADA", "TELUGU", "MALAYALAM"]),
  transliteration: z.boolean(),
});

export type PanchangamProfile = z.infer<typeof panchangamProfileSchema>;

export const DEFAULT_PANCHANGAM_PROFILE: PanchangamProfile = Object.freeze({
  id: "vakya-thanjavur",
  name: "Thanjavur, Tamil Nadu, India",
  tradition: "VAKYA",
  region: "TAMIL",
  timezone: "Asia/Kolkata",
  latitude: 10.786999,
  longitude: 79.137825,
  solarMonthConvention: "TAMIL_SOLAR",
  sunriseSource: "Vakya v0.17 source profile",
  sourceVersion: "v24.12.0",
  language: "ENGLISH",
  transliteration: true,
});

export function parsePanchangamProfile(value: unknown): PanchangamProfile {
  return panchangamProfileSchema.parse(value);
}
