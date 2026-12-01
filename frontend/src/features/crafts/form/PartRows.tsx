import { useFieldArray, type UseFormReturn } from "react-hook-form";

import { TextField } from "@/components/form/TextField";

import type { Material, Tool } from "../types";

import { ColorRows } from "./ColorRows";
import { DimensionRows } from "./DimensionRows";
import { ItemPicker } from "./ItemPicker";
import {
  emptyPart,
  MAX_MATERIALS,
  MAX_PARTS,
  MAX_TOOLS,
  type ChosenItem,
  type CraftFormValues,
} from "./schema";

const changed = { shouldValidate: true, shouldDirty: true };

type CreateItem = (name: string, description?: string, wikidataId?: string) => Promise<ChosenItem>;

/**
 * Parts of the craft, such as a metal blade and a wooden handle. Each part has a name, the
 * materials it is made of, and its own tools, dimensions, and colors.
 */
export function PartRows({
  form,
  materials,
  tools,
  onCreateMaterial,
  onCreateTool,
  craftTypeName,
}: {
  form: UseFormReturn<CraftFormValues>;
  materials: Material[] | undefined;
  tools: Tool[] | undefined;
  onCreateMaterial: CreateItem;
  onCreateTool: CreateItem;
  craftTypeName?: string;
}) {
  const {
    control,
    register,
    setValue,
    watch,
    formState: { errors },
  } = form;
  const { fields, append, remove } = useFieldArray({ control, name: "parts" });
  const rows = watch("parts");
  const error = errors.parts?.message ?? errors.parts?.root?.message;

  return (
    <div className="space-y-3">
      <p className="font-semibold text-deep-sea">Parts (optional)</p>
      <p className="text-sm text-stone-600">
        When parts of the craft differ, such as a metal blade and a wooden handle, add each part
        with its materials, and the tools, dimensions, and colors of that part. The tools,
        materials, dimensions, and colors elsewhere on the form are for the whole craft.
      </p>
      {fields.map((field, index) => {
        const name = rows[index]?.name.trim();
        return (
          // No entry animation: a kept opacity animation would make each part its own stacking
          // context, and the next part would then cover this part's suggestion list.
          <fieldset
            key={field.id}
            className="space-y-4 rounded-sm border border-stone-200 bg-white p-4"
          >
            <legend className="sr-only">{name || `Part ${index + 1}`}</legend>
            <div className="flex flex-wrap items-end gap-3">
              <TextField
                label="Part name"
                className="min-w-0 flex-1"
                placeholder="For example, Blade"
                maxLength={80}
                autoComplete="off"
                error={errors.parts?.[index]?.name?.message}
                {...register(`parts.${index}.name`)}
              />
              <button
                type="button"
                className="mb-2.5 text-sm font-medium text-red-800 underline"
                onClick={() => remove(index)}
              >
                Remove <span className="sr-only">{name || `part ${index + 1}`}</span>
              </button>
            </div>
            <ItemPicker
              label={name ? `Materials of ${name}` : "Materials of this part"}
              noun="material"
              optional={false}
              items={materials}
              value={rows[index]?.materials ?? []}
              onChange={(value) => setValue(`parts.${index}.materials`, value, changed)}
              onCreate={onCreateMaterial}
              craftTypeName={craftTypeName}
              max={MAX_MATERIALS}
              error={errors.parts?.[index]?.materials?.message}
            />
            <ItemPicker
              label={name ? `Tools for ${name}` : "Tools for this part"}
              noun="tool"
              items={tools}
              value={rows[index]?.tools ?? []}
              onChange={(value) => setValue(`parts.${index}.tools`, value, changed)}
              onCreate={onCreateTool}
              craftTypeName={craftTypeName}
              max={MAX_TOOLS}
              error={errors.parts?.[index]?.tools?.message}
            />
            <DimensionRows
              form={form}
              name={`parts.${index}.dimensions`}
              title={
                name ? `Dimensions of ${name} (optional)` : "Dimensions of this part (optional)"
              }
            />
            <ColorRows
              form={form}
              name={`parts.${index}.colors`}
              title={name ? `Colors of ${name} (optional)` : "Colors of this part (optional)"}
              showHint={false}
            />
          </fieldset>
        );
      })}
      {fields.length < MAX_PARTS && (
        <button
          type="button"
          className="btn-secondary px-3 py-1.5"
          onClick={() => append(emptyPart)}
        >
          Add a part
        </button>
      )}
      {error && <p className="text-sm text-red-700">{error}</p>}
    </div>
  );
}
