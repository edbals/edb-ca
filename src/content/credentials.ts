import { acresResearch, ubcSauder } from '@/content/hero'

export interface CredentialEntry {
  /** The lead line: a role, an award, a certificate. */
  role: string
  /** Second line. Absent on awards and certificates, where the name says it. */
  organisation?: string
  /** One concrete line, e.g. a specialisation or where the work was done. */
  descriptor?: string
  /** Date range. Omitted rather than guessed. */
  period?: string
  /** Outcome, set where the result is the point rather than the dates. */
  result?: string
  href?: string
  /** A listed security. Renders as a quote card with its price and chart. */
  ticker?: string
  /** Ed's own write-up on this entry, on this site. Links the card there and
   *  says so, so a holding he has covered is marked as his research. */
  research?: string
}

export interface CredentialSection {
  id: string
  label: string
  entries?: readonly CredentialEntry[]
  /** Stands in where there is nothing to list yet. Stated plainly rather
   *  than leaving the heading over an empty space. */
  pending?: string
  /** Folds shut by default. For the supporting record , memberships, awards,
   *  certificates , which matter to a reader who is checking, and are noise to
   *  one who is skimming. */
  collapsed?: boolean
}

/**
 * The record, split by what each part actually is. One undifferentiated list
 * of "experience" put a degree, a job and a volunteer post on the same
 * footing; these are different kinds of thing and a reader skimming for one of
 * them shouldn't have to read all three.
 *
 * Every entry here is taken from the résumé, so the two can't contradict each
 * other in front of a recruiter reading both.
 *
 * Sections with nothing in them yet still print, because the absence is itself
 * informative: it says the work exists and isn't published, not that it was
 * never considered.
 */
export const credentialSections: readonly CredentialSection[] = [
  {
    id: 'education',
    label: 'Education',
    entries: [
      {
        role: 'Bachelor of Commerce',
        organisation: ubcSauder.name,
        descriptor: 'Finance & Business Technology Management (Intended)',
        period: 'September 2025 - May 2029',
        href: ubcSauder.href,
      },
    ],
  },
  {
    id: 'experience',
    label: 'Experience',
    entries: [
      {
        role: 'Junior Analyst',
        organisation: 'Sauder Investment Group',
        descriptor: 'Vancouver, BC',
        period: 'November 2026 - Present',
      },
      {
        role: 'President',
        organisation: acresResearch.name,
        descriptor: 'Jakarta, Indonesia',
        period: 'December 2026 - Present',
        href: acresResearch.href,
      },
      {
        role: 'Director of Research II',
        organisation: acresResearch.name,
        descriptor: 'Jakarta, Indonesia',
        period: 'June 2024 - December 2026',
        href: acresResearch.href,
      },
      {
        role: 'Project Support',
        organisation: 'Pertamina Retail',
        descriptor: 'Jakarta, Indonesia',
        period: 'August 2024 - December 2024',
      },
    ],
  },
  {
    id: 'boards',
    collapsed: true,
    label: 'Boards & Memberships',
    entries: [
      {
        role: 'Curriculum Head',
        organisation: 'SIS Investment Club',
        descriptor: 'Jakarta, Indonesia',
        period: 'January 2025 - May 2025',
      },
      {
        role: 'Founder',
        organisation: 'Hopeful Hearts Indonesia',
        descriptor: 'Jakarta, Indonesia',
        period: 'January 2024 - May 2025',
      },
    ],
  },
  {
    id: 'awards',
    collapsed: true,
    label: 'Awards',
    entries: [
      {
        role: 'Outstanding International Student Award',
        result: '$15,000',
      },
      {
        role: 'Junior Economic Club of Canada Writing Competition',
        result: '1st place',
      },
      {
        role: 'International Economics Olympiad Essay Challenge',
        result: 'Top 25 global',
      },
      {
        role: 'Deloitte × TransLink Case Competition',
        result: 'Top 5 of 50',
      },
    ],
  },
  {
    id: 'certifications',
    collapsed: true,
    label: 'Certifications',
    entries: [
      { role: 'Wharton Introduction to Corporate Finance', result: 'In progress' },
      { role: 'Bloomberg Market Concepts' },
      { role: 'Bloomberg Finance Fundamentals' },
      { role: 'Goldman Sachs Risk Management Job Simulation' },
      { role: 'Claude 101' },
    ],
  },
  {
    id: 'funds',
    label: 'Funds Managed',
    pending: 'Coming soon',
  },
  {
    id: 'holdings',
    label: 'Reported Holdings',
    entries: [
      {
        ticker: 'TLN',
        role: 'Talen Energy Corporation',
        research: '/research/talen-energy',
      },
      {
        ticker: 'VOO',
        role: 'Vanguard S&P 500 ETF',
      },
    ],
  },
]
