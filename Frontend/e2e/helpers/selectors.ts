import type { Page, Locator } from "@playwright/test";

export const pageHeading = (page: Page): Locator =>
  page.getByRole("heading", { level: 1 });

export const dialog = (page: Page): Locator => page.getByRole("dialog");

export const dataTable = (page: Page): Locator =>
  page.locator("table[data-testid='data-table'], table").first();

export const validationError = (page: Page): Locator =>
  page.getByText(/vui lòng|bắt buộc|không hợp lệ/i).first();

export const sidebarNav = (page: Page): Locator =>
  page.locator("aside[class*='sidebar-gradient']");

export const bottomTabBar = (page: Page): Locator =>
  page.locator("nav.fixed.bottom-0");
