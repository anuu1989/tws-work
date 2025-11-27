import { describe, test, expect } from "vitest";

// Simple utility functions for testing
const add = (a: number, b: number): number => a + b;
const multiply = (a: number, b: number): number => a * b;
const capitalize = (str: string): string => str.charAt(0).toUpperCase() + str.slice(1);

describe("Utility Functions", () => {
  test("should add two numbers correctly", () => {
    expect(add(2, 3)).toBe(5);
    expect(add(-1, 1)).toBe(0);
    expect(add(0, 0)).toBe(0);
  });

  test("should multiply two numbers correctly", () => {
    expect(multiply(2, 3)).toBe(6);
    expect(multiply(-2, 3)).toBe(-6);
    expect(multiply(0, 5)).toBe(0);
  });

  test("should capitalize strings correctly", () => {
    expect(capitalize("hello")).toBe("Hello");
    expect(capitalize("world")).toBe("World");
    expect(capitalize("a")).toBe("A");
  });

  test("should handle array operations", () => {
    const numbers = [1, 2, 3, 4, 5];
    expect(numbers.length).toBe(5);
    expect(numbers.filter(n => n > 3)).toEqual([4, 5]);
    expect(numbers.map(n => n * 2)).toEqual([2, 4, 6, 8, 10]);
  });

  test("should handle object operations", () => {
    const obj = { name: "test", value: 42 };
    expect(obj.name).toBe("test");
    expect(obj.value).toBe(42);
    expect(Object.keys(obj)).toEqual(["name", "value"]);
  });
});