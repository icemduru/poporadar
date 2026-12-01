import type { Lang } from "../i18n/translations";

const FRIENDLY_NAMES: Record<string, { en: string; fi: string }> = {
  FI: { en: "All Finland", fi: "Koko Suomi" },
  "01": { en: "East Uusimaa (Porvoo)", fi: "Itä-Uusimaa (Porvoo)" },
  "02": { en: "Central Uusimaa (Hyvinkää)", fi: "Keski-Uusimaa (Hyvinkää)" },
  "03": { en: "West Uusimaa (Espoo)", fi: "Länsi-Uusimaa (Espoo)" },
  "04": { en: "Vantaa & Kerava", fi: "Vantaa ja Kerava" },
  "05": { en: "Southwest Finland (Turku)", fi: "Varsinais-Suomi (Turku)" },
  "06": { en: "Satakunta (Pori)", fi: "Satakunta (Pori)" },
  "07": { en: "Kanta-Häme (Hämeenlinna)", fi: "Kanta-Häme (Hämeenlinna)" },
  "08": { en: "Pirkanmaa (Tampere)", fi: "Pirkanmaa (Tampere)" },
  "09": { en: "Päijät-Häme (Lahti)", fi: "Päijät-Häme (Lahti)" },
  "10": { en: "Kymenlaakso (Kotka/Kouvola)", fi: "Kymenlaakso (Kotka/Kouvola)" },
  "11": { en: "South Karelia (Lappeenranta)", fi: "Etelä-Karjala (Lappeenranta)" },
  "12": { en: "South Savo (Mikkeli)", fi: "Etelä-Savo (Mikkeli)" },
  "13": { en: "North Savo (Kuopio)", fi: "Pohjois-Savo (Kuopio)" },
  "14": { en: "North Karelia (Joensuu)", fi: "Pohjois-Karjala (Joensuu)" },
  "15": { en: "Central Finland (Jyväskylä)", fi: "Keski-Suomi (Jyväskylä)" },
  "16": { en: "South Ostrobothnia (Seinäjoki)", fi: "Etelä-Pohjanmaa (Seinäjoki)" },
  "17": { en: "Ostrobothnia (Vaasa)", fi: "Pohjanmaa (Vaasa)" },
  "18": { en: "Central Ostrobothnia (Kokkola)", fi: "Keski-Pohjanmaa (Kokkola)" },
  "19": { en: "North Ostrobothnia (Oulu)", fi: "Pohjois-Pohjanmaa (Oulu)" },
  "20": { en: "Kainuu (Kajaani)", fi: "Kainuu (Kajaani)" },
  "21": { en: "Lapland (Rovaniemi)", fi: "Lappi (Rovaniemi)" },
  "90": { en: "Helsinki", fi: "Helsinki" },
  "91": { en: "Åland (Mariehamn)", fi: "Ahvenanmaa (Maarianhamina)" },
};

export function formatRegionName(
  regionCode: string,
  lang: Lang,
  fallbackEn?: string,
  fallbackFi?: string,
): string {
  const entry = FRIENDLY_NAMES[regionCode];
  if (entry) {
    return lang === "fi" ? entry.fi : entry.en;
  }
  return (lang === "fi" ? fallbackFi : fallbackEn) || regionCode;
}
