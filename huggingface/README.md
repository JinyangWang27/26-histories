---
license: cc-by-4.0
language:
- zh
pretty_name: 二十六史
task_categories:
- text-generation
tags:
- history
- chinese-history
- classical-chinese
- literary-chinese
size_categories:
- 1K<n<10K
configs:
- config_name: default
  data_files:
  - split: train
    path: data/train-*.parquet
---

# 二十六史

Markdown格式的二十六史，获历朝代纳为正统的史书，又称“正史”。二十六史在二十四史的基础上增加《新元史》和《清史稿》。二十四史上起传说的黄帝，止于明朝崇祯十七年（1644年）。

适用于
- RAG快速构建embedding
- Obsidian

更新至清史稿

GitHub 仓库：[JinyangWang27/26-histories](https://github.com/JinyangWang27/26-histories)（含 Parquet 构建脚本）

## 使用方法

```python
from datasets import load_dataset

ds = load_dataset("JinyangWang27/chinese-official-histories", split="train")
shiji = ds.filter(lambda x: x["book"] == "史记")
```

Parquet 文件每行一卷（含附录、序等），共 4,104 行，不含目录文件。原始 Markdown 文件保留在 `二十六史/` 目录下。

| 字段 | 说明 |
|---|---|
| `book` | 书名 |
| `book_index` | 书的顺序（1–26） |
| `chapter_index` | 卷在书中的顺序 |
| `chapter` | 卷号，如“卷一”；附录、序等为空 |
| `title` | 卷名 |
| `text` | Markdown 全文 |
| `path` | 对应的 Markdown 文件路径 |

## 已知缺失

本数据集并非完整全文：部分表格内容未收录，原处以“（表略）”“（表格略）”等字样标记，共 247 处，涉及 192 卷：史记（1 卷）、汉书（9 卷）、晋书（1 卷）、宋书（2 卷）、新唐书（22 卷）、新五代史（2 卷）、宋史（42 卷）、辽史（11 卷）、金史（4 卷）、元史（13 卷）、明史（20 卷）、新元史（11 卷）、清史稿（54 卷）。另可能有少数缺失未作标记。

如需排除这些卷：

```python
ds = ds.filter(lambda x: "表略）" not in x["text"] and "表格略）" not in x["text"])
```

## 总目录

[史记](二十六史/史记/目录.md)

[汉书](二十六史/汉书/目录.md)

[后汉书](二十六史/后汉书/目录.md)

[三国志](二十六史/三国志/目录.md)

[晋书](二十六史/晋书/目录.md)

[宋书](二十六史/宋书/目录.md)

[南齐书](二十六史/南齐书/目录.md)

[梁书](二十六史/梁书/目录.md)

[陈书](二十六史/陈书/目录.md)

[魏书](二十六史/魏书/目录.md)

[北齐书](二十六史/北齐书/目录.md)

[周书](二十六史/周书/目录.md)

[隋书](二十六史/隋书/目录.md)

[南史](二十六史/南史/目录.md)

[北史](二十六史/北史/目录.md)

[旧唐书](二十六史/旧唐书/目录.md)

[新唐书](二十六史/新唐书/目录.md)

[旧五代史](二十六史/旧五代史/目录.md)

[新五代史](二十六史/新五代史/目录.md)

[宋史](二十六史/宋史/目录.md)

[辽史](二十六史/辽史/目录.md)

[金史](二十六史/金史/目录.md)

[元史](二十六史/元史/目录.md)

[明史](二十六史/明史/目录.md)

[新元史](二十六史/新元史/目录.md)

[清史稿](二十六史/清史稿/目录.md)


## TODO

1. 表略，表格略

## 来源

由本人自行整理为 Markdown 格式。

## 许可

本数据集采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 许可。
