import type { ContractAnalysisResult, ContractSummary, SubmitContractRequest } from './types';
import { msalInstance, loginRequest } from './authConfig';

const BASE_URL = '/portal';
const isDev = import.meta.env.DEV;
const hasMsalConfig = Boolean(import.meta.env.VITE_AZURE_CLIENT_ID);

async function getAuthToken(): Promise<string> {
  if (isDev && !hasMsalConfig) {
    return 'dev-token';
  }

  const accounts = msalInstance.getAllAccounts();
  if (accounts.length === 0) {
    await msalInstance.loginRedirect(loginRequest);
    return '';
  }

  try {
    const response = await msalInstance.acquireTokenSilent({
      ...loginRequest,
      account: accounts[0],
    });
    return response.accessToken;
  } catch {
    await msalInstance.acquireTokenRedirect(loginRequest);
    return '';
  }
}

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const token = await getAuthToken();
  const res = await fetch(`${BASE_URL}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
      ...options?.headers,
    },
  });
  if (!res.ok) {
    const msg = await res.text();
    throw new Error(`API error ${res.status}: ${msg}`);
  }
  return res.json() as Promise<T>;
}

export async function submitContract(req: SubmitContractRequest): Promise<ContractAnalysisResult> {
  return apiFetch<ContractAnalysisResult>('/contracts/submit', {
    method: 'POST',
    body: JSON.stringify(req),
  });
}

export async function getContracts(): Promise<ContractSummary[]> {
  return apiFetch<ContractSummary[]>('/contracts');
}

export async function getContractById(id: string): Promise<ContractAnalysisResult> {
  return apiFetch<ContractAnalysisResult>(`/contracts/${id}`);
}
