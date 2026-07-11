import { apiFile, apiRequest } from './http';
import { authService, documentService, productService, transactionService } from './services';

jest.mock('./http', () => ({
  apiFile: jest.fn(),
  apiRequest: jest.fn(),
}));

const requestMock = jest.mocked(apiRequest);
const fileMock = jest.mocked(apiFile);

describe('advanced service contracts', () => {
  beforeEach(() => {
    requestMock.mockReset();
    fileMock.mockReset();
  });

  it('binds step-up grants to one transaction quote', async () => {
    requestMock.mockResolvedValue({} as never);
    await authService.stepUp('1978', 'transaction', 'quote-42');
    expect(requestMock).toHaveBeenCalledWith('/v1/auth/step-up', {
      method: 'POST',
      body: { pin: '1978', purpose: 'transaction', resourceId: 'quote-42' },
    });
  });

  it('sends idempotency and resource-bound step-up headers when confirming', async () => {
    requestMock.mockResolvedValue({} as never);
    await transactionService.create('quote-42', 'idem-1', 'grant-1');
    expect(requestMock).toHaveBeenCalledWith('/v1/transactions', {
      method: 'POST',
      body: { quoteId: 'quote-42' },
      headers: {
        'Idempotency-Key': 'idem-1',
        'X-Step-Up-Token': 'grant-1',
      },
    });
  });

  it('preserves the simulation discriminant at the plural endpoint', async () => {
    requestMock.mockResolvedValue({} as never);
    await productService.simulate('mortgage-1', {
      kind: 'mortgageRateChange',
      rateChangeBps: 50,
      horizonMonths: 36,
    });
    expect(requestMock).toHaveBeenCalledWith('/v1/products/mortgage-1/simulations', {
      method: 'POST',
      body: { kind: 'mortgageRateChange', rateChangeBps: 50, horizonMonths: 36 },
    });
  });

  it('uses grounded document explanation and acknowledgement receipt endpoints', async () => {
    requestMock.mockResolvedValue({} as never);
    fileMock.mockResolvedValue({} as Response);
    await documentService.explain('terms-1', { language: 'sv', question: 'Vad betyder räntan?' });
    await documentService.acknowledgementReceipt('terms-1');
    expect(requestMock).toHaveBeenCalledWith('/v1/documents/terms-1/explanations', {
      method: 'POST',
      body: { language: 'sv', question: 'Vad betyder räntan?' },
    });
    expect(fileMock).toHaveBeenCalledWith('/v1/documents/terms-1/acknowledgement-receipt');
  });
});
