import type { students as it } from "../it/students";

export const students: typeof it = {
  students: {
    label: "Students",
    desc: "Find other 42 Roma students.",
    bar: "STUDENTS.EXE",
    placeholder: "Search by login or name…",
    hint: "Students not on the app yet show up too: Enter opens the exact login.",
    notInApp: "not on the app yet",
    noResults: "No student found. Try the exact login and press Enter.",
    error: "Couldn't load the students list.",
    pagination: "Students pagination",
    total: "{n} students",
    pageOf: "Page {page} of {pages}",
    prev: "Previous page",
    next: "Next page",
  },
};
