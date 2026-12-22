import {
  Building2Icon,
  BadgeCheckIcon,
  StoreIcon,
  LaptopIcon,
  HardHatIcon,
} from "lucide-vue-next";

// Account roles, in the order they are offered. Labels: i18n roles.<value>.
export const ROLES = [
  { value: "company", icon: Building2Icon },
  { value: "self_employed", icon: BadgeCheckIcon },
  { value: "light_entrepreneur", icon: StoreIcon },
  { value: "freelancer", icon: LaptopIcon },
  { value: "employee", icon: HardHatIcon },
];

// Roles that own a firm. Matches FIRM_ROLES on the server.
export const FIRM_ROLES = ["company", "self_employed"];

// Roles that join firms (the others create their own). Matches JOINER_ROLES on the server.
export const JOINER_ROLES = ["employee", "light_entrepreneur", "freelancer"];

export const roleIcon = (value) =>
  ROLES.find((r) => r.value === value)?.icon ?? null;
