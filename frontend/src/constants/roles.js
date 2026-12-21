import {
  Building2Icon,
  BadgeCheckIcon,
  StoreIcon,
  LaptopIcon,
  HardHatIcon,
} from "lucide-vue-next";

// Account roles, in the order they are offered. Labels: i18n roles.<value>.
export const ROLES = [
  { value: "employee", icon: HardHatIcon },
  { value: "self_employed", icon: BadgeCheckIcon },
  { value: "light_entrepreneur", icon: StoreIcon },
  { value: "freelancer", icon: LaptopIcon },
  { value: "company", icon: Building2Icon },
];

export const roleIcon = (value) =>
  ROLES.find((r) => r.value === value)?.icon ?? null;
