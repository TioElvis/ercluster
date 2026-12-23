import { request } from "@/shared/lib/api";
import type { StudentPage, StudentPreview } from "./types";

export const studentsApi = {
  page: (q: string, page: number, pageSize = 20) =>
    request<StudentPage>(
      `/students/page?q=${encodeURIComponent(q)}&page=${page}&page_size=${pageSize}`,
    ),
  preview: (q: string, signal?: AbortSignal) =>
    request<StudentPreview[]>(`/students/preview?q=${encodeURIComponent(q)}`, { signal }),
};
