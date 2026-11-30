def get_replies(comment):
    try:
        return {
            "id": comment.id,
            "comment": comment.comment,
            "replies": [get_replies(reply) for reply in comment.replies.all()],
        }
    except RecursionError:
        return {
            "id": comment.id,
            "comment": comment.comment,
            "replies": [get_replies(reply) for reply in comment.replies.all()],
        }
