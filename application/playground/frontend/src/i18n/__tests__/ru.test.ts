import { describe, expect, it } from "vitest";

import { detectBrowserLocale } from "../I18nProvider";
import { loadRegisteredLocale } from "../loader";

describe("browser locale detection", () => {
  it("matches exact tags, then the base language", () => {
    expect(detectBrowserLocale(["ru"])).toBe("ru");
    expect(detectBrowserLocale(["ru-KZ", "en-US"])).toBe("ru");
    expect(detectBrowserLocale(["pt-BR"])).toBe("pt-BR");
    expect(detectBrowserLocale(["ja-JP"])).toBe("ja");
  });

  it("serves Russian to Kazakh and Central Asian browsers without their own pack", () => {
    expect(detectBrowserLocale(["kk-KZ"])).toBe("ru");
    expect(detectBrowserLocale(["kk"])).toBe("ru");
    expect(detectBrowserLocale(["uz-UZ", "en"])).toBe("ru");
  });

  it("respects preference order and ignores unknown languages", () => {
    expect(detectBrowserLocale(["fr-FR", "es-ES"])).toBe("es");
    expect(detectBrowserLocale(["en-GB", "ru"])).toBe("en-US");
    expect(detectBrowserLocale(["zh-TW"])).toBe("zh-Hant");
    expect(detectBrowserLocale(["zh-CN"])).toBe("zh-Hans");
    expect(detectBrowserLocale(["fr-FR", "de"])).toBeNull();
    expect(detectBrowserLocale([])).toBeNull();
  });
});

describe("ru pack", () => {
  it("loads a translated catalog", async () => {
    const messages = await loadRegisteredLocale("ru");
    expect(messages["locale.english"]).toBeTruthy();
    expect(messages["catalog.personaCatalog.pick"]).not.toBe("Pick who to simulate");
  });
});
