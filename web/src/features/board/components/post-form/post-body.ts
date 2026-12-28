import type { PostFormValues } from "./post-form";

/** The form values as the API wants them. */
export function toPostBody(values: PostFormValues) {
  return {
    title: values.title || null,
    content: values.content,
    category: values.category,
    post_type: values.postType,
    max_participants: values.maxParticipants,
    poll_mode: values.pollMode,
    poll_multi: values.pollMulti,
    poll_public: values.pollPublic,
    options: values.options,
    participate: values.participate,
  };
}
