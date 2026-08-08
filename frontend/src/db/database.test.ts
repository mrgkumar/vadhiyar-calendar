import { describe, expect, it } from "vitest";
import { databaseName, VadhiyarDatabase } from "./database";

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
});
