import type { common as it } from "../it/common";

export const common: typeof it = {
  common: {
    close: "Close",
    retry: "Retry",
    cancel: "Cancel",
    save: "Save",
    publish: "Post",
    sending: "Sending",
    edit: "Edit",
    delete: "Delete",
    full: "full",
    confirm: "Confirm",
    wait: "Please wait",
    confirmBar: "CONFIRM.EXE",
  },
  boot: { connecting: "Connecting to the cluster" },
  community: "We are a community from Rome",
  wake: {
    title: "The server is waking up",
    body: "Booting the cluster back up, just a moment",
    elapsed: "Waiting: {time}",
    explain:
      "The server runs on free hosting that goes to sleep when nobody uses it: the first wake-up can take up to a minute. No need to reload, it continues on its own.",
    slow: "It's taking longer than usual.",
  },
  footer:
    "ercluster — code, peer learning and a beer after the push. · No admins, just community. · We are a community from Rome.",
  notFound: {
    bar: "ERROR 404.EXE",
    barSub: "system error",
    title: "Page not found",
    body: "This page doesn't exist — or it got lost somewhere in the cluster. Maybe the URL is wrong or the link is old.",
    term1: "C:\\ERCLUSTER> cd %requested_page%",
    term2: "! Path not found — exit 404",
    home: "Back to the Board",
    events: "Go to Events",
  },
};
