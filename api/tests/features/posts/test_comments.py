"""Comment threads."""

from __future__ import annotations


async def _comment(client, post_id, **body):
    return await client.post(f"/posts/{post_id}/comments", json={"content": "ciao", **body})


async def test_reply_refers_to_the_parent_author(client, users, new_post):
    post = await new_post()
    parent = (await _comment(client, post["id"])).json()
    assert parent["is_mine"] is True

    client.auth_ctx.current = users["bob"]
    reply = (await _comment(client, post["id"], parent_id=parent["id"])).json()
    assert (reply["parent_id"], reply["reply_to"]) == (parent["id"], "alice")
    detail = (await client.get(f"/posts/{post['id']}")).json()
    assert detail["comment_count"] == 2
    assert [c["reply_to"] for c in detail["comments"]].count("alice") == 1


async def test_deleting_the_parent_keeps_the_reply(client, new_post):
    post = await new_post()
    parent = (await _comment(client, post["id"])).json()
    await _comment(client, post["id"], parent_id=parent["id"])
    assert (await client.delete(f"/comments/{parent['id']}")).status_code == 204
    (reply,) = (await client.get(f"/posts/{post['id']}")).json()["comments"]
    assert (reply["parent_id"], reply["reply_to"]) == (None, None)


async def test_rules(client, users, new_post):
    post, other = await new_post(), await new_post()
    comment = (await _comment(client, post["id"])).json()
    assert (await _comment(client, other["id"], parent_id=comment["id"])).status_code == 404
    assert (await _comment(client, post["id"], content="  ")).status_code == 422
    client.auth_ctx.current = users["bob"]
    assert (await client.delete(f"/comments/{comment['id']}")).status_code == 403
