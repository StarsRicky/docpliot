import re


async def run(ctx, args):
    rows = [x.strip() for x in re.split(r"[\n；;]+", args.text) if x.strip()]
    if args.format == "summary":
        return "。".join(re.split(r"[。！？\n]", args.text)[:3])[:300]
    if args.format == "markdown_table":
        cells = [x.replace("|", r"\|") for x in rows]
        return "| 序号 | 内容 |\n|---|---|\n" + "\n".join(
            f"| {i} | {x} |" for i, x in enumerate(cells, 1)
        )
    if args.format == "numbered_list":
        return "\n".join(f"{i}. {x}" for i, x in enumerate(rows, 1))
    return "\n".join("- " + x for x in rows)
