export interface CccdQrData {
  cccd?: string;
  full_name?: string;
  date_of_birth?: string;
  gender?: string;
  place_of_origin?: string;
  permanent_address?: string;
  raw_text: string;
}

type LooseRecord = Record<string, unknown>;

function compactWhitespace(value: string) {
  return value.replace(/\s+/g, " ").trim();
}

function normalizeKey(value: string) {
  return value
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .replace(/[^a-zA-Z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "")
    .toLowerCase();
}

function normalizeDate(value?: string) {
  if (!value) return undefined;
  const trimmed = compactWhitespace(value);

  if (/^\d{2}\/\d{2}\/\d{4}$/.test(trimmed)) return trimmed;

  if (/^\d{4}-\d{2}-\d{2}$/.test(trimmed)) {
    const [year, month, day] = trimmed.split("-");
    return `${day}/${month}/${year}`;
  }

  if (/^\d{8}$/.test(trimmed)) {
    const currentYear = new Date().getFullYear() + 1;
    const firstFour = Number(trimmed.slice(0, 4));
    if (firstFour >= 1900 && firstFour <= currentYear) {
      return `${trimmed.slice(6, 8)}/${trimmed.slice(4, 6)}/${trimmed.slice(0, 4)}`;
    }
    return `${trimmed.slice(0, 2)}/${trimmed.slice(2, 4)}/${trimmed.slice(4, 8)}`;
  }

  return trimmed;
}

function normalizeGender(value?: string) {
  if (!value) return undefined;
  const trimmed = compactWhitespace(value);
  const normalized = normalizeKey(trimmed);

  if (["nam", "male", "m"].includes(normalized)) return "Nam";
  if (["nu", "n", "female", "f"].includes(normalized)) return "Nữ";

  return trimmed;
}

function normalizeCccd(value?: string) {
  if (!value) return undefined;
  const digits = value.replace(/\D/g, "");
  return digits || compactWhitespace(value);
}

function firstNonEmpty(...values: Array<unknown>) {
  for (const value of values) {
    if (typeof value === "string" && compactWhitespace(value)) {
      return compactWhitespace(value);
    }
  }
  return undefined;
}

function pickField(record: LooseRecord, candidates: string[]) {
  const normalizedRecord = new Map<string, unknown>();
  for (const [key, value] of Object.entries(record)) {
    normalizedRecord.set(normalizeKey(key), value);
  }

  for (const candidate of candidates) {
    const value = normalizedRecord.get(normalizeKey(candidate));
    if (typeof value === "string" && compactWhitespace(value)) {
      return compactWhitespace(value);
    }
  }

  return undefined;
}

function finalize(rawText: string, partial: Omit<CccdQrData, "raw_text"> | null) {
  if (!partial) return null;

  const data: CccdQrData = {
    cccd: normalizeCccd(partial.cccd),
    full_name: partial.full_name ? compactWhitespace(partial.full_name) : undefined,
    date_of_birth: normalizeDate(partial.date_of_birth),
    gender: normalizeGender(partial.gender),
    place_of_origin: partial.place_of_origin
      ? compactWhitespace(partial.place_of_origin)
      : undefined,
    permanent_address: partial.permanent_address
      ? compactWhitespace(partial.permanent_address)
      : undefined,
    raw_text: rawText,
  };

  const hasUsefulField = Object.entries(data).some(
    ([key, value]) => key !== "raw_text" && typeof value === "string" && value.length > 0,
  );

  return hasUsefulField ? data : null;
}

function fromObject(rawText: string, record: LooseRecord) {
  return finalize(rawText, {
    cccd: pickField(record, [
      "cccd",
      "citizen_id",
      "citizen_identity",
      "id",
      "id_number",
      "personal_identification",
      "personal_identification_number",
      "so_cccd",
      "so_dinh_danh_ca_nhan",
    ]),
    full_name: pickField(record, [
      "full_name",
      "fullname",
      "name",
      "ho_ten",
      "ho_va_ten",
    ]),
    date_of_birth: pickField(record, [
      "date_of_birth",
      "dob",
      "birth_date",
      "ngay_sinh",
    ]),
    gender: pickField(record, ["gender", "gioi_tinh", "sex"]),
    place_of_origin: pickField(record, [
      "place_of_origin",
      "que_quan",
      "origin_place",
      "place_of_birth",
      "noi_sinh",
      "noi_dang_ky_khai_sinh",
    ]),
    permanent_address: firstNonEmpty(
      pickField(record, [
        "permanent_address",
        "thuong_tru",
        "dia_chi_thuong_tru",
        "noi_thuong_tru",
        "place_of_residence",
        "residence",
      ]),
      pickField(record, ["address", "dia_chi", "noi_cu_tru"]),
    ),
  });
}

function fromKeyValueText(rawText: string) {
  const lines = rawText
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean);

  if (lines.length < 2) return null;

  const record: LooseRecord = {};
  for (const line of lines) {
    const delimiter = line.includes(":") ? ":" : line.includes("=") ? "=" : null;
    if (!delimiter) continue;
    const [key, ...rest] = line.split(delimiter);
    const value = rest.join(delimiter).trim();
    if (!key || !value) continue;
    record[key.trim()] = value;
  }

  return Object.keys(record).length > 0 ? fromObject(rawText, record) : null;
}

function looksLikeDate(value?: string) {
  if (!value) return false;
  return /^\d{2}\/\d{2}\/\d{4}$/.test(value) || /^\d{8}$/.test(value);
}

function fromPipeText(rawText: string) {
  const parts = rawText
    .split("|")
    .map((part) => compactWhitespace(part))
    .filter(Boolean);

  if (parts.length < 5) return null;

  if (parts.length >= 7 && looksLikeDate(parts[parts.length - 1])) {
    return finalize(rawText, {
      cccd: parts[0],
      full_name: parts[2] ?? parts[1],
      date_of_birth: parts[3],
      gender: parts[4],
      permanent_address: parts[5],
    });
  }

  if (parts.length >= 6 && looksLikeDate(parts[parts.length - 1])) {
    // Format: CCCD|NAME|DOB|GENDER|PERMANENT_ADDRESS|ISSUE_DATE
    return finalize(rawText, {
      cccd: parts[0],
      full_name: parts[1],
      date_of_birth: parts[2],
      gender: parts[3],
      permanent_address: parts[4],
      // issue_date (parts[parts.length - 1]) is not in CccdQrData, skip
    });
  }

  if (parts.length >= 6) {
    return finalize(rawText, {
      cccd: parts[0],
      full_name: parts[1],
      date_of_birth: parts[2],
      gender: parts[3],
      place_of_origin: parts[4],
      permanent_address: parts[5],
    });
  }

  return finalize(rawText, {
    cccd: parts[0],
    full_name: parts[1],
    date_of_birth: parts[2],
    gender: parts[3],
    permanent_address: parts[4],
  });
}

export function parseCccdQrPayload(rawPayload: string) {
  const rawText = rawPayload.trim();
  if (!rawText) return null;

  try {
    const parsed = JSON.parse(rawText) as unknown;
    if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
      const fromJson = fromObject(rawText, parsed as LooseRecord);
      if (fromJson) return fromJson;
    }
  } catch {
    // Ignore JSON parsing errors and continue with text-based strategies.
  }

  const fromKeyValue = fromKeyValueText(rawText);
  if (fromKeyValue) return fromKeyValue;

  const fromPipe = fromPipeText(rawText);
  if (fromPipe) return fromPipe;

  return finalize(rawText, {
    cccd: rawText.match(/\b\d{12}\b/)?.[0],
  });
}
