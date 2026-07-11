import { expect, test, type Page } from '@playwright/test';

const email = process.env.E2E_EMAIL ?? 'demo@tomorrow.se';
const pin = process.env.E2E_PIN ?? '1978';

async function login(page: Page) {
  await page.goto('/');
  await page.getByTestId('auth-email-input').fill(email);
  await page.getByTestId('auth-pin-input').fill(pin);

  const loginResponse = page.waitForResponse(
    (response) => response.url().includes('/v1/auth/login') && response.request().method() === 'POST',
  );
  await page.getByTestId('auth-submit').click();
  await expect((await loginResponse).ok()).toBeTruthy();
  await expect(page.getByTestId('tab-home')).toBeVisible();
}

test.describe.serial('Tomorrow customer journey', () => {
  test('persists the complete seeded self-service journey', async ({ page }) => {
    await login(page);

    const actionCenterItem = page.locator('[data-testid^="action-center-item-"]').first();
    await expect(actionCenterItem).toBeVisible();
    await actionCenterItem.click();
    await expect(page).toHaveURL(/\/(notices|documents|cases|transactions)\//);
    await page.goBack();
    await expect(page.getByTestId('tab-home')).toBeVisible();

    await page.getByTestId('tab-products').click();
    const product = page.getByTestId('products-screen').getByTestId('product-row-prod-mortgage');
    await expect(product).toBeVisible();
    await product.click();
    await expect(page).toHaveURL(/\/products\//);

    const simulatorEntry = page.locator('[data-testid^="product-simulate-"]').first();
    await expect(simulatorEntry).toBeVisible();
    await simulatorEntry.click();
    await expect(page.getByTestId('product-simulator-screen')).toBeVisible();
    await page.getByTestId('simulation-amount-input').fill('10000');
    const simulationResponse = page.waitForResponse(
      (response) =>
        /\/v1\/products\/[^/]+\/simulations(?:\?|$)/.test(response.url()) &&
        response.request().method() === 'POST',
    );
    await page.getByTestId('simulation-submit').click();
    expect((await simulationResponse).ok()).toBeTruthy();
    await expect(page.getByTestId('simulation-result')).toBeVisible();
    await page.goBack();
    await expect(page.getByTestId('product-detail-screen')).toBeVisible();
    await page.goBack();
    await expect(page.getByTestId('tab-documents')).toBeVisible();

    await page.getByTestId('tab-documents').click();
    const documentRow = page.getByTestId('documents-screen').getByTestId('document-row-doc-mortgage-terms');
    await expect(documentRow).toBeVisible();
    await documentRow.click();

    await page
      .getByTestId('document-explanation-question')
      .fill('What is the mortgage interest rate?');
    const explanationResponse = page.waitForResponse(
      (response) =>
        /\/v1\/documents\/[^/]+\/explanations(?:\?|$)/.test(response.url()) &&
        response.request().method() === 'POST',
    );
    await page.locator('[data-testid^="document-explain-"]').first().click();
    expect((await explanationResponse).ok()).toBeTruthy();
    await expect(page.getByTestId('document-explanation-result')).toBeVisible();
    await expect(page.locator('[data-testid^="document-citation-"]').first()).toBeVisible();

    const openDocument = page.locator('[data-testid^="document-open-"]').first();
    const pdfResponsePromise = page.waitForResponse(
      (response) =>
        /\/v1\/documents\/[^/]+\/file(?:\?|$)/.test(response.url()) &&
        response.request().method() === 'GET',
    );
    await openDocument.click();
    const pdfResponse = await pdfResponsePromise;
    expect(pdfResponse.ok()).toBeTruthy();
    expect(pdfResponse.headers()['content-type']).toContain('application/pdf');

    const documentAcknowledge = page.locator('[data-testid^="document-acknowledge-"]').first();
    if (await documentAcknowledge.isVisible().catch(() => false)) {
      const acknowledgement = page.waitForResponse(
        (response) =>
          /\/v1\/documents\/[^/]+\/acknowledge(?:\?|$)/.test(response.url()) &&
          response.request().method() === 'POST',
      );
      await documentAcknowledge.click();
      expect((await acknowledgement).ok()).toBeTruthy();

      const receiptButton = page.locator('[data-testid^="document-ack-receipt-"]').first();
      await expect(receiptButton).toBeVisible();
      const receiptResponse = page.waitForResponse(
        (response) =>
          /\/v1\/documents\/[^/]+\/acknowledgement-receipt(?:\?|$)/.test(response.url()) &&
          response.request().method() === 'GET',
      );
      await receiptButton.click();
      const receipt = await receiptResponse;
      expect(receipt.ok()).toBeTruthy();
      expect(receipt.headers()['content-type']).toContain('application/pdf');
    }

    await page.goBack();
    await expect(page.getByTestId('tab-inbox')).toBeVisible();
    await page.getByTestId('tab-inbox').click();
    const notice = page.locator('[data-testid^="notice-row-"]').first();
    await expect(notice).toBeVisible();
    await notice.click();
    const noticeAcknowledge = page.locator('[data-testid^="notice-acknowledge-"]').first();
    if (await noticeAcknowledge.isVisible().catch(() => false)) {
      const acknowledgement = page.waitForResponse(
        (response) =>
          /\/v1\/notices\/[^/]+\/acknowledge(?:\?|$)/.test(response.url()) &&
          response.request().method() === 'POST',
      );
      await noticeAcknowledge.click();
      expect((await acknowledgement).ok()).toBeTruthy();
    }

    await page.goBack();
    await expect(page.getByTestId('tab-support')).toBeVisible();
    await page.getByTestId('tab-support').click();
    await page
      .getByTestId('support-description-input')
      .fill('I cannot find the updated interest condition for my savings account.');
    const assistResponse = page.waitForResponse(
      (response) =>
        response.url().includes('/v1/support/assist') &&
        response.request().method() === 'POST' &&
        response.ok(),
    );
    await page.getByTestId('support-assist-button').click();
    const assistPayload = await (await assistResponse).json();
    expect(['ollama', 'google', 'fallback']).toContain(assistPayload.mode);
    await expect(page.getByTestId('support-summary-input')).not.toHaveValue('');

    const createCaseResponse = page.waitForResponse(
      (response) => /\/v1\/cases(?:\?|$)/.test(response.url()) && response.request().method() === 'POST',
    );
    await page.getByTestId('support-create-case-button').click();
    expect((await createCaseResponse).ok()).toBeTruthy();
    await expect(page.getByTestId('case-message-input')).toBeVisible();
    await page.getByTestId('case-message-input').fill('The document from June is the one I mean.');
    const replyResponse = page.waitForResponse(
      (response) =>
        /\/v1\/cases\/[^/]+\/messages(?:\?|$)/.test(response.url()) &&
        response.request().method() === 'POST',
    );
    await page.getByTestId('case-reply-button').click();
    expect((await replyResponse).ok()).toBeTruthy();

    await page.goBack();
    await expect(page.getByTestId('tab-support')).toBeVisible();
    await page.getByTestId('profile-button').click();

    await page.getByTestId('profile-transactions-link').click();
    await page.getByTestId('transaction-new-transfer').click();
    await page.getByTestId('transaction-amount-input').fill('100');
    const quoteResponse = page.waitForResponse(
      (response) =>
        /\/v1\/transactions\/quotes(?:\?|$)/.test(response.url()) &&
        response.request().method() === 'POST',
    );
    await page.getByTestId('transaction-request-quote').click();
    expect((await quoteResponse).ok()).toBeTruthy();
    await page.getByTestId('transaction-review-continue').click();
    await page.getByTestId('transaction-step-up-pin').fill(pin);
    const stepUpResponse = page.waitForResponse(
      (response) => response.url().includes('/v1/auth/step-up') && response.request().method() === 'POST',
    );
    const transactionResponse = page.waitForResponse(
      (response) => /\/v1\/transactions(?:\?|$)/.test(response.url()) && response.request().method() === 'POST',
    );
    await page.getByTestId('transaction-confirm').click();
    expect((await stepUpResponse).ok()).toBeTruthy();
    expect((await transactionResponse).ok()).toBeTruthy();
    await expect(page.getByTestId('transaction-confirmation-screen')).toBeVisible();
    const transactionReceiptResponse = page.waitForResponse(
      (response) =>
        /\/v1\/transactions\/[^/]+\/receipt(?:\?|$)/.test(response.url()) &&
        response.request().method() === 'GET',
    );
    await page.getByTestId('transaction-open-receipt').click();
    const transactionReceipt = await transactionReceiptResponse;
    expect(transactionReceipt.ok()).toBeTruthy();
    expect(transactionReceipt.headers()['content-type']).toContain('application/pdf');
    await page.getByTestId('transaction-done').click();

    const transactionsScreen = page.locator('[data-testid="transactions-screen"]:visible');
    await expect(transactionsScreen).toBeVisible();
    await transactionsScreen.getByRole('button', { name: /back/i }).click();
    await expect(transactionsScreen).toBeVisible();
    await transactionsScreen.getByRole('button', { name: /back/i }).click();
    const profileScreen = page.locator('[data-testid="profile-screen"]:visible');
    await expect(profileScreen).toBeVisible();
    await expect(profileScreen.getByTestId('profile-lab-link')).toBeVisible();
    await profileScreen.getByTestId('profile-lab-link').click();
    const labEvaluationResponse = page.waitForResponse(
      (response) => response.url().includes('/v1/lab/evals') && response.request().method() === 'POST',
    );
    await page.getByTestId('lab-run-offline').click();
    const evaluation = await labEvaluationResponse;
    expect(evaluation.ok()).toBeTruthy();
    expect((await evaluation.json()).status).toBe('passed');
    await expect(page.locator('[data-testid^="lab-eval-"]').first()).toBeVisible();
    await page.goBack();

    await page.getByTestId('settings-language-sv').click();
    await expect(page.getByTestId('logout-button')).toContainText(/Logga ut/i);
    await page.getByTestId('settings-language-en').click();
    await expect(page.getByTestId('logout-button')).toContainText(/Log out/i);

    const emailPreference = page.getByRole('switch', { name: /email notifications/i });
    const initialEmailState = await emailPreference.isChecked();
    const preferenceResponse = page.waitForResponse(
      (response) =>
        response.url().includes('/v1/me/preferences') && response.request().method() === 'PATCH',
    );
    await emailPreference.click();
    expect((await preferenceResponse).ok()).toBeTruthy();
    await expect.poll(() => emailPreference.isChecked()).toBe(!initialEmailState);

    const logoutResponse = page.waitForResponse(
      (response) => response.url().includes('/v1/auth/logout') && response.request().method() === 'POST',
    );
    await page.getByTestId('logout-button').click();
    expect((await logoutResponse).ok()).toBeTruthy();
    await expect(page.getByTestId('auth-submit')).toBeVisible();
  });

  test('fits small phone, tablet, and desktop widths without horizontal overflow', async ({ page }) => {
    await login(page);

    await page.getByTestId('tab-products').click();
    await page
      .getByTestId('products-screen')
      .getByTestId('product-row-prod-mortgage')
      .click();
    await expect(page.getByTestId('product-detail-screen')).toBeVisible();
    await page.goBack();
    await page.getByTestId('tab-home').click();
    await expect(page.getByTestId('tab-home')).toBeVisible();

    for (const viewport of [
      { width: 320, height: 740 },
      { width: 768, height: 1024 },
      { width: 1440, height: 900 },
    ]) {
      await page.setViewportSize(viewport);
      await expect(page.getByTestId('tab-home')).toBeVisible();
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth > window.innerWidth + 1,
      );
      expect(overflow, `horizontal overflow at ${viewport.width}px`).toBeFalsy();
    }

    await page.keyboard.press('Tab');
    const hasKeyboardFocus = await page.evaluate(
      () => document.activeElement !== null && document.activeElement !== document.body,
    );
    expect(hasKeyboardFocus).toBeTruthy();
  });
});
