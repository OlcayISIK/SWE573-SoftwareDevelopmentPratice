import type { ReactNode } from "react";
import { Link } from "react-router";

import { Tooltip } from "@/components/Tooltip";
import { ReportItemButton } from "@/features/moderation/components/ReportDialog";

import { formatAmount, formatDimensions, type Dimension } from "../../attributes";
import { formatCraftDate } from "../../craftDate";
import { placeName } from "../../place";
import type { CraftDetail, NamedItem } from "../../types";
import { Swatch } from "../Swatch";

function Fact({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <dt className="text-xs font-semibold uppercase tracking-wider text-stone-500">{label}</dt>
      <dd className="mt-0.5">{children}</dd>
    </div>
  );
}

function ItemList({ kind, items }: { kind: "tool" | "material"; items: NamedItem[] }) {
  return (
    <ul className="flex flex-wrap gap-1.5">
      {items.map((item) => (
        <li key={item.id}>
          <Tooltip text={item.description}>
            {(describedBy) => (
              // Crafts that use the item are found by searching for its name.
              <Link
                to={`/crafts?search=${encodeURIComponent(item.name)}`}
                className="inline-block rounded-full bg-moss-wash px-2.5 py-0.5 text-sm font-medium text-moss-dark transition-colors hover:bg-moss hover:text-white"
                aria-describedby={describedBy}
              >
                {item.name}
              </Link>
            )}
          </Tooltip>
          <ReportItemButton kind={kind} item={item} />
        </li>
      ))}
    </ul>
  );
}

type Part = CraftDetail["parts"][number];

/** A part's size, weight, and volume, e.g. "length 30 cm · 250 g". */
function partMeasures(dimensions: Dimension[]): string | null {
  const measures = [
    formatDimensions(dimensions),
    formatAmount(dimensions, "weight"),
    formatAmount(dimensions, "volume"),
  ].filter(Boolean);
  return measures.length ? measures.join(" · ") : null;
}

function PartDetails({ part }: { part: Part }) {
  const measures = partMeasures(part.dimensions as Dimension[]);
  return (
    <>
      <span className="block text-sm font-medium text-stone-800">{part.name}</span>
      <div className="mt-1 space-y-1.5 border-l-2 border-stone-200 pl-3">
        <ItemList kind="material" items={part.materials} />
        {part.tools.length > 0 && (
          <div>
            <span className="text-xs text-stone-500">Made with</span>
            <ItemList kind="tool" items={part.tools} />
          </div>
        )}
        {measures && <p className="text-sm text-stone-700">{measures}</p>}
        {part.colors.length > 0 && (
          <ul className="flex flex-wrap gap-1.5" aria-label={`Colors of ${part.name}`}>
            {part.colors.map((color) => (
              <li key={color} className="flex items-center gap-1">
                <Swatch color={color} className="h-4 w-4 rounded-full" />
                <span className="font-mono text-xs text-stone-600">{color}</span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </>
  );
}

/**
 * The craft's lookup items and place. Each links to the crafts that share it, and items that
 * users added can be reported from here.
 */
export function CraftFacts({ craft }: { craft: CraftDetail }) {
  const { category, craft_type: craftType, culture, tools, materials, parts } = craft;
  const places = craft.places.filter((place) => placeName(place));

  return (
    <section
      aria-labelledby="facts-heading"
      className="rounded-xl bg-white p-5 shadow-sm ring-1 ring-stone-200"
    >
      <h2 id="facts-heading" className="text-lg font-semibold">
        Craft facts
      </h2>
      <dl className="mt-3 space-y-3">
        <Fact label="Category">
          <Tooltip text={category.description}>
            {(describedBy) => (
              <Link
                to={`/crafts?category=${category.slug}`}
                className="underline"
                aria-describedby={describedBy}
              >
                {category.name}
              </Link>
            )}
          </Tooltip>
          <ReportItemButton kind="category" item={category} />
        </Fact>
        <Fact label="Craft type">
          <Tooltip text={craftType.description}>
            {(describedBy) => (
              <Link
                to={`/crafts?category=${category.slug}&craft_type=${craftType.id}`}
                className="underline"
                aria-describedby={describedBy}
              >
                {craftType.name}
              </Link>
            )}
          </Tooltip>
          <ReportItemButton kind="craft_type" item={craftType} />
        </Fact>
        <Fact label="Date">
          {formatCraftDate(craft.date) ?? <span className="text-stone-600">Unknown</span>}
        </Fact>
        {culture && (
          <Fact label="Culture">
            <Tooltip text={culture.description}>
              {(describedBy) => (
                <Link
                  to={`/crafts?culture=${culture.id}`}
                  className="underline"
                  aria-describedby={describedBy}
                >
                  {culture.name}
                </Link>
              )}
            </Tooltip>
            <ReportItemButton kind="culture" item={culture} />
            {culture.homeland && (
              <span className="block text-sm text-stone-600">{culture.homeland}</span>
            )}
          </Fact>
        )}
        {tools.length > 0 && (
          <Fact label="Tools">
            <ItemList kind="tool" items={tools} />
          </Fact>
        )}
        {materials.length > 0 && (
          <Fact label="Materials">
            <ItemList kind="material" items={materials} />
          </Fact>
        )}
        {parts.length > 0 && (
          <Fact label="Parts">
            <ul className="space-y-2">
              {parts.map((part) => (
                <li key={part.id}>
                  <PartDetails part={part} />
                </li>
              ))}
            </ul>
          </Fact>
        )}
        {places.length > 0 && (
          <Fact label={places.length > 1 ? "Places" : "Place"}>
            <ul className="space-y-0.5">
              {places.map((place) => (
                <li key={place.id}>
                  {place.city}
                  {place.city && place.country && ", "}
                  {place.country ? (
                    <Link
                      to={`/crafts?country=${encodeURIComponent(place.country)}`}
                      className="underline"
                    >
                      {place.country}
                    </Link>
                  ) : null}
                  {place.is_origin && <span className="ml-1 text-sm text-stone-600">(origin)</span>}
                </li>
              ))}
            </ul>
          </Fact>
        )}
      </dl>
    </section>
  );
}
