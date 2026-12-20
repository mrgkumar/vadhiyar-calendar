import { describe, expect, it } from "vitest";
import { databaseName, ensureVakyaPanchangamCache, VAKYA_SOURCE_END_DATE, VAKYA_SOURCE_ROW_COUNT, VAKYA_SOURCE_START_DATE, VAKYA_SOURCE_VERSION, VadhiyarDatabase } from "./database";

describe("database identity", () => {
  it("partitions by environment, Google subject, and dataset generation", () => {
    expect(databaseName({ environment: "test", googleSubject: "sub-a", datasetGeneration: "one" })).toBe("vadhiyar-test-sub-a-one");
    expect(databaseName({ environment: "test", googleSubject: "sub-b", datasetGeneration: "one" })).not.toBe(databaseName({ environment: "test", googleSubject: "sub-a", datasetGeneration: "one" }));
  });
  it("declares the foundation stores", () => {
    const db = new VadhiyarDatabase({ environment: "test", googleSubject: "sub", datasetGeneration: "one" });
    expect(db.tables.map((table) => table.name)).toEqual(expect.arrayContaining(["clients", "events", "eventSeries", "panchangamDates", "pendingMutations", "syncState"]));
    void db.delete();
  });
  it("declares the rolling Vakya source window", () => {
    expect(VAKYA_SOURCE_ROW_COUNT).toBe(3653);
    expect(VAKYA_SOURCE_START_DATE).toBe("2026-12-14");
    expect(VAKYA_SOURCE_END_DATE).toBe("2036-12-13");
  });
  it("bootstraps the curated Vakya cache without demo workspace records", async () => {
    const db = new VadhiyarDatabase({ environment: "test", googleSubject: "panchangam", datasetGeneration: "pilot" });
    await ensureVakyaPanchangamCache(db);
    expect(await db.panchangamDates.count()).toBe(VAKYA_SOURCE_ROW_COUNT);
    expect(await db.panchangamDates.where("gregorianDate").equals(VAKYA_SOURCE_START_DATE).first()).toMatchObject({ gregorianDate: VAKYA_SOURCE_START_DATE, sourceVersion: VAKYA_SOURCE_VERSION });
    expect(await db.clients.count()).toBe(0);
    await db.delete();
  });
});
