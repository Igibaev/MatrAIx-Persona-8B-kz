import { describe, expect, it } from "vitest";

import ru from "@/i18n/messages/ru.json";
import { taskCardTagLabel } from "./taskCardLabels";

const t = (key: string) => (ru as Record<string, string>)[key] ?? key;

describe("taskCardTagLabel", () => {
  it("localizes known task.toml difficulty and domain values", () => {
    expect(taskCardTagLabel({ label: "Easy", tone: "secondary" }, t)).toBe("Простая");
    expect(taskCardTagLabel({ label: "Commerce-retail", tone: "accent" }, t)).toBe(
      "Розничная торговля",
    );
    expect(taskCardTagLabel({ label: "software", tone: "accent" }, t)).toBe("ПО и IT");
  });

  it("keeps unknown values and still translates the task kind", () => {
    expect(taskCardTagLabel({ label: "robotics", tone: "accent" }, t)).toBe("Robotics");
    expect(taskCardTagLabel({ taskKind: "example", tone: "neutral" }, t)).toBe(
      ru["cockpitSetup.taskKind.example"],
    );
  });
});
