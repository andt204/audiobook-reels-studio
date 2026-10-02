/**
 * Shared placeholder definitions for Prompt Templates.
 * Gemini Phase 1 script generator replaces these tokens.
 */

export const ALL_PLACEHOLDERS = [
  '{topic}',
  '{message}',
  '{outline}',
  '{closing_line}',
  '{used_topics}',
  '{keywords}',
] as const;

export type PromptPlaceholder = typeof ALL_PLACEHOLDERS[number];

export const REQUIRED_PLACEHOLDERS = [
  '{topic}',
  '{message}',
  '{outline}',
  '{closing_line}',
  '{used_topics}',
  '{keywords}',
] as const;

export const OPTIONAL_PLACEHOLDERS: readonly string[] = [];

export interface PlaceholderValidationResult {
  isValid: boolean;
  missingRequired: string[];
  recognizedUsed: string[];
  unrecognizedTokens: string[];
}

export function validatePromptPlaceholders(prompt: string): PlaceholderValidationResult {
  const missingRequired = REQUIRED_PLACEHOLDERS.filter((p) => !prompt.includes(p));
  const recognizedUsed = ALL_PLACEHOLDERS.filter((p) => prompt.includes(p));

  // Find any tokens like {something} that are not in ALL_PLACEHOLDERS
  const matches = prompt.match(/\{[a-zA-Z0-9_]+\}/g) || [];
  const unrecognizedTokens = Array.from(new Set(matches)).filter(
    (token) => !ALL_PLACEHOLDERS.includes(token as PromptPlaceholder)
  );

  return {
    isValid: missingRequired.length === 0,
    missingRequired,
    recognizedUsed,
    unrecognizedTokens,
  };
}
