// Pure validation, shared by tests and Edge handler. Never accept arbitrary message text.
export const INQUIRY_TYPES = ["school","homeschool_group","tutoring_business","university","training_company","corporate","other"] as const;
export const INQUIRY_ROLES = ["owner","educator","training_manager","administrator","other"] as const;
export const INQUIRY_SIZES = ["1-10","11-50","51-250","251+","not_sure"] as const;
export const INQUIRY_OBJECTIVES = ["pilot","tutoring","staff_training","learning_assessment","other"] as const;
const LANG = ["en","ar","de","es","fr"] as const;
const SOURCES = ["newsletter","linkedin","youtube","partner","direct_or_unknown"] as const;
const EMAIL = /^[^\s@<>()",;:]{1,64}@[a-z0-9-]+(\.[a-z0-9-]+)+$/i;
function item<T extends readonly string[]>(arr:T, value:unknown): T[number] | undefined {
  return typeof value === "string" && (arr as readonly string[]).includes(value) ? value as T[number] : undefined;
}
export type Inquiry = {
  email:string; organization_name:string; organization_type:typeof INQUIRY_TYPES[number];
  role:typeof INQUIRY_ROLES[number]; size_range:typeof INQUIRY_SIZES[number];
  objective:typeof INQUIRY_OBJECTIVES[number]; lang:typeof LANG[number]; source:typeof SOURCES[number];
};
export function parseInquiry(body: unknown): Inquiry | null {
  if (!body || typeof body !== "object" || Array.isArray(body)) return null;
  const b=body as Record<string,unknown>;
  if (b.consent !== true || b.adult_confirmed !== true) return null;
  const email=typeof b.email==="string"?b.email.trim().toLowerCase():"";
  const organization_name=typeof b.organization_name==="string"?b.organization_name.trim().replace(/\s+/g," "):"";
  const organization_type=item(INQUIRY_TYPES,b.organization_type), role=item(INQUIRY_ROLES,b.role);
  const size_range=item(INQUIRY_SIZES,b.size_range), objective=item(INQUIRY_OBJECTIVES,b.objective);
  const lang=item(LANG,b.lang),source=item(SOURCES,b.source);
  if (!EMAIL.test(email)||email.length>254||organization_name.length<2||organization_name.length>120||
      /[<>\x00-\x1f\x7f]/.test(organization_name)||!organization_type||!role||!size_range||!objective||!lang||!source) return null;
  return {email,organization_name,organization_type,role,size_range,objective,lang,source};
}
