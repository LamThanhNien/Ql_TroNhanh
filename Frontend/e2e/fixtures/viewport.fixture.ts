import type { Page } from "@playwright/test";
import { expect } from "@playwright/test";
import { sidebarNav, bottomTabBar } from "../helpers/selectors";

/** Assert mobile layout: BottomTabBar visible, Sidebar hidden. */
export async function expectMobileNav(page: Page) {
  await expect(bottomTabBar(page)).toBeVisible();
  await expect(sidebarNav(page)).toBeHidden();
}

/** Assert desktop/tablet layout: Sidebar visible, BottomTabBar hidden. */
export async function expectDesktopSidebar(page: Page) {
  await expect(sidebarNav(page)).toBeVisible();
  await expect(bottomTabBar(page)).toBeHidden();
}

/** Detect viewport class from current page width. */
export async function viewportClass(page: Page): Promise<"mobile" | "tablet" | "desktop"> {
  const width = page.viewportSize()?.width ?? 1280;
  if (width < 640) return "mobile";
  if (width < 1024) return "tablet";
  return "desktop";
}
