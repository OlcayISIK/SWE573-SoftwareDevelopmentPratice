import type { Path } from "react-hook-form";
import { z } from "zod";

import {
  DIMENSION_TYPES,
  DIMENSION_UNITS,
  unitsFor,
  type CraftAttributes,
  type Dimension,
  type DimensionType,
} from "../attributes";
import { parseColor, toStoredColor } from "../colors";
import type { PracticeStatus } from "../practiceStatus";
import type { CraftDetail } from "../types";

export const MAX_TOOLS = 20;
export const MAX_MATERIALS = 20;
export const MAX_PARTS = 10;
export const MAX_COLORS = 10;
export const MAX_PLACES = 10;

const required = (message: string) => z.string().trim().min(1, message);

const positive = (message: string) =>
  z
    .string()
    .trim()
    .min(1, message)
    .refine((value) => Number(value) > 0, "Enter a number greater than 0.");

const PIN_MESSAGE = "Pin the location: use Pin address or click the map.";

const coordinate = (limit: number) =>
  z
    .string()
    .trim()
    .min(1, PIN_MESSAGE)
    .refine(
      (value) => Number.isFinite(Number(value)) && Math.abs(Number(value)) <= limit,
      PIN_MESSAGE,
    );

const chosenItem = z.object({ id: z.number(), name: z.string() });

const place = z.object({
  address: required("Enter the address of this place.").max(255),
  city: z.string(),
  country: z.string(),
  latitude: coordinate(90),
  longitude: coordinate(180),
});

const color = z.object({
  code: z
    .string()
    .trim()
    .min(1, "Pick a color or type its code.")
    .refine(
      (value) => parseColor(value) !== null,
      "Use a hex code (#1e40af), rgb(), hsl(), or a color name.",
    ),
});

const dimension = z
  .object({
    type: z.enum(DIMENSION_TYPES),
    value: positive("Enter the amount."),
    unit: z.enum(DIMENSION_UNITS),
  })
  .refine((row) => unitsFor(row.type).includes(row.unit), {
    path: ["unit"],
    message: "Pick a unit for this measure.",
  });

const toolList = z.array(chosenItem).max(MAX_TOOLS, `Choose at most ${MAX_TOOLS} tools.`);

/** Colors of the whole craft or of one part, each listed once whatever its opacity. */
const colorList = z
  .array(color)
  .max(MAX_COLORS, `Add at most ${MAX_COLORS} colors.`)
  .superRefine((rows, context) => {
    const seen = new Set<string>();
    rows.forEach((row, index) => {
      const hex = parseColor(row.code)?.hex;
      if (!hex) return;
      if (seen.has(hex)) {
        context.addIssue({
          code: z.ZodIssueCode.custom,
          path: [index, "code"],
          message: "This color is already listed.",
        });
      }
      seen.add(hex);
    });
  });

/** Dimensions of the whole craft or of one part, each measure entered once. */
const dimensionList = z.array(dimension).superRefine((rows, context) => {
  const seen = new Set<DimensionType>();
  rows.forEach((row, index) => {
    if (seen.has(row.type)) {
      context.addIssue({
        code: z.ZodIssueCode.custom,
        path: [index, "type"],
        message: "This dimension is already entered.",
      });
    }
    seen.add(row.type);
  });
});

/** A part with its own materials, tools, colors, and dimensions. */
const part = z.object({
  name: required("Name the part, such as Blade or Handle.").max(80),
  materials: z
    .array(chosenItem)
    .min(1, "Choose what this part is made of.")
    .max(MAX_MATERIALS, `Choose at most ${MAX_MATERIALS} materials.`),
  tools: toolList,
  colors: colorList,
  dimensions: dimensionList,
});

export const craftFormSchema = z.object({
  name: required("Enter the name of the craft.").max(150),
  category: required("Choose a category."),
  craft_type: required("Choose a craft type."),
  culture: required("Choose the culture the craft belongs to."),
  tools: toolList,
  materials: z.array(chosenItem).max(MAX_MATERIALS, `Choose at most ${MAX_MATERIALS} materials.`),
  /** Parts with their own materials, tools, colors, and dimensions, such as a metal blade. */
  parts: z
    .array(part)
    .max(MAX_PARTS, `Add at most ${MAX_PARTS} parts.`)
    .superRefine((rows, context) => {
      const seen = new Set<string>();
      rows.forEach((row, index) => {
        const name = row.name.trim().toLowerCase();
        if (!name) return;
        if (seen.has(name)) {
          context.addIssue({
            code: z.ZodIssueCode.custom,
            path: [index, "name"],
            message: "This part is already listed.",
          });
        }
        seen.add(name);
      });
    }),
  places: z
    .array(place)
    .min(1, "Add the place the craft comes from.")
    .max(MAX_PLACES, `Add at most ${MAX_PLACES} places.`)
    .superRefine((rows, context) => {
      const seen = new Set<string>();
      rows.forEach((row, index) => {
        if (!row.latitude || !row.longitude) return;
        const point = `${Number(row.latitude).toFixed(6)},${Number(row.longitude).toFixed(6)}`;
        if (seen.has(point)) {
          context.addIssue({
            code: z.ZodIssueCode.custom,
            path: [index, "address"],
            message: "This place is already listed.",
          });
        }
        seen.add(point);
      });
    }),
  /** The index of the place that is the origin, or "" when all places are equal. */
  origin: z.string(),
  description: required("Describe the craft."),
  story: z.string(),
  practice_status: z.enum(["unknown", "living", "endangered", "no_longer_practiced"]),
  practice_status_source: z.string().max(500, "Keep the source under 500 characters."),
  colors: colorList,
  date: z
    .object({
      kind: z.enum(["unknown", "year", "day"]),
      year: z.string(),
      era: z.enum(["ad", "bc"]),
      circa: z.boolean(),
      day: z.string(),
    })
    .superRefine((date, context) => {
      if (date.kind === "year") {
        const year = Number(date.year.trim());
        if (!date.year.trim() || !Number.isInteger(year) || year < 1) {
          context.addIssue({
            code: z.ZodIssueCode.custom,
            path: ["year"],
            message: "Enter the year as a whole number, such as 500.",
          });
        } else if (date.era === "ad" && year > new Date().getFullYear()) {
          context.addIssue({
            code: z.ZodIssueCode.custom,
            path: ["year"],
            message: "The year cannot be in the future.",
          });
        }
      }
      if (date.kind === "day") {
        if (!date.day) {
          context.addIssue({
            code: z.ZodIssueCode.custom,
            path: ["day"],
            message: "Enter the date.",
          });
        } else if (date.day > new Date().toISOString().slice(0, 10)) {
          context.addIssue({
            code: z.ZodIssueCode.custom,
            path: ["day"],
            message: "The date cannot be in the future.",
          });
        }
      }
    }),
  attributes: z.object({
    dimensions: dimensionList,
    distinguishing_features: z.string().max(1000),
  }),
});

export type CraftFormValues = z.infer<typeof craftFormSchema>;
export type DimensionRow = CraftFormValues["attributes"]["dimensions"][number];
export type ChosenItem = z.infer<typeof chosenItem>;
export type ColorRow = CraftFormValues["colors"][number];
export type PlaceRow = CraftFormValues["places"][number];
export type PartRow = CraftFormValues["parts"][number];

const PLACE_FIELDS = Array.from({ length: MAX_PLACES }, (_, index) =>
  (["address", "latitude", "longitude"] as const).map(
    (field) => `places.${index}.${field}` as const,
  ),
).flat();

const PART_FIELDS = Array.from({ length: MAX_PARTS }, (_, index) =>
  (["name", "materials", "tools", "colors", "dimensions"] as const).map(
    (field) => `parts.${index}.${field}` as const,
  ),
).flat();

/** Every field the form renders, used to place server errors next to the right input. */
export const CRAFT_FORM_FIELDS: readonly Path<CraftFormValues>[] = [
  "name",
  "category",
  "craft_type",
  "culture",
  "tools",
  "materials",
  "parts",
  ...PART_FIELDS,
  "places",
  ...PLACE_FIELDS,
  "description",
  "story",
  "practice_status",
  "practice_status_source",
  "date",
  "date.year",
  "date.day",
  "colors",
  "attributes.dimensions",
  "attributes.distinguishing_features",
];

export const emptyPlace: PlaceRow = {
  address: "",
  city: "",
  country: "",
  latitude: "",
  longitude: "",
};

export const emptyCraftForm: CraftFormValues = {
  name: "",
  category: "",
  craft_type: "",
  culture: "",
  tools: [],
  materials: [],
  parts: [],
  places: [emptyPlace],
  origin: "",
  description: "",
  story: "",
  practice_status: "unknown",
  practice_status_source: "",
  date: { kind: "unknown", year: "", era: "ad", circa: false, day: "" },
  colors: [],
  attributes: {
    dimensions: [],
    distinguishing_features: "",
  },
};

export const emptyPart: PartRow = {
  name: "",
  materials: [],
  tools: [],
  colors: [],
  dimensions: [],
};

export const newDimension: DimensionRow = { type: "height", value: "", unit: "cm" };

export interface CraftPayload {
  name: string;
  category: number;
  craft_type: number;
  culture: number;
  tools: number[];
  materials: number[];
  parts: {
    name: string;
    materials: number[];
    tools: number[];
    colors: string[];
    dimensions: Dimension[];
  }[];
  places: {
    address: string;
    city: string;
    country: string;
    latitude: number;
    longitude: number;
    is_origin: boolean;
  }[];
  description: string;
  story: string;
  practice_status: PracticeStatus;
  practice_status_source: string;
  date:
    | { kind: "unknown" }
    | { kind: "year"; year: number; circa: boolean }
    | { kind: "day"; day: string };
  colors: string[];
  attributes: CraftAttributes;
}

/** Years before the common era are sent as negative numbers, so 500 BC is -500. */
function toDatePayload(date: CraftFormValues["date"]): CraftPayload["date"] {
  if (date.kind === "year") {
    const year = Number(date.year.trim());
    return { kind: "year", year: date.era === "bc" ? -year : year, circa: date.circa };
  }
  if (date.kind === "day") return { kind: "day", day: date.day };
  return { kind: "unknown" };
}

const toDimensions = (rows: DimensionRow[]) =>
  rows.map((row) => ({ ...row, value: Number(row.value) }));

const toColors = (rows: ColorRow[]) => rows.map((row) => toStoredColor(parseColor(row.code)!));

export function toPayload(values: CraftFormValues): CraftPayload {
  const { attributes } = values;
  const payloadAttributes: CraftAttributes = {};
  if (attributes.dimensions.length) {
    payloadAttributes.dimensions = toDimensions(attributes.dimensions);
  }
  if (attributes.distinguishing_features.trim()) {
    payloadAttributes.distinguishing_features = attributes.distinguishing_features.trim();
  }

  return {
    name: values.name.trim(),
    category: Number(values.category),
    craft_type: Number(values.craft_type),
    culture: Number(values.culture),
    tools: values.tools.map((item) => item.id),
    materials: values.materials.map((item) => item.id),
    parts: values.parts.map((row) => ({
      name: row.name.trim(),
      materials: row.materials.map((item) => item.id),
      tools: row.tools.map((item) => item.id),
      colors: toColors(row.colors),
      dimensions: toDimensions(row.dimensions),
    })),
    places: values.places.map((row, index) => ({
      address: row.address.trim(),
      city: row.city,
      country: row.country,
      latitude: Number(row.latitude),
      longitude: Number(row.longitude),
      is_origin: String(index) === values.origin,
    })),
    description: values.description.trim(),
    story: values.story.trim(),
    practice_status: values.practice_status,
    // An unknown status has nothing to cite.
    practice_status_source:
      values.practice_status === "unknown" ? "" : values.practice_status_source.trim(),
    date: toDatePayload(values.date),
    colors: toColors(values.colors),
    attributes: payloadAttributes,
  };
}

const fromDimensions = (rows: Dimension[]): DimensionRow[] =>
  rows.map((row) => ({ ...row, value: String(row.value) }));

/** A part as the form edits it; parts in older drafts have no tools, colors, or dimensions. */
export function toPartRow(row: Partial<PartRow>): PartRow {
  return { ...emptyPart, ...row };
}

export function fromCraft(craft: CraftDetail): CraftFormValues {
  const attributes = craft.attributes as CraftAttributes;
  const chosen = ({ id, name }: { id: number; name: string }) => ({ id, name });
  return {
    name: craft.name,
    category: String(craft.category.id),
    craft_type: String(craft.craft_type.id),
    culture: craft.culture ? String(craft.culture.id) : "",
    tools: craft.tools.map(chosen),
    materials: craft.materials.map(chosen),
    parts: craft.parts.map((row) => ({
      name: row.name,
      materials: row.materials.map(chosen),
      tools: row.tools.map(chosen),
      colors: row.colors.map((code) => ({ code })),
      dimensions: fromDimensions(row.dimensions as Dimension[]),
    })),
    places: craft.places.map((row) => ({
      address: row.address,
      city: row.city,
      country: row.country,
      latitude: String(row.latitude),
      longitude: String(row.longitude),
    })),
    origin: String(craft.places.findIndex((row) => row.is_origin)).replace("-1", ""),
    description: craft.description,
    story: craft.story,
    practice_status: craft.practice_status as PracticeStatus,
    practice_status_source: craft.practice_status_source,
    date: {
      kind: craft.date.kind,
      year: craft.date.year ? String(Math.abs(craft.date.year)) : "",
      era: (craft.date.year ?? 0) < 0 ? "bc" : "ad",
      circa: craft.date.circa,
      day: craft.date.day ?? "",
    },
    colors: craft.colors.map((code) => ({ code })),
    attributes: {
      dimensions: fromDimensions(attributes.dimensions ?? []),
      distinguishing_features: attributes.distinguishing_features ?? "",
    },
  };
}
