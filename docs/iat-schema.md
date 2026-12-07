# Import map JSON

`iat_json.py` writes the same data as `restore_imports.py` but as JSON, so
the dump can be diffed between two builds of the same sample.

## Top level

| field | type | meaning |
| --- | --- | --- |
| `schema` | integer | format version, currently `1` |
| `image_base` | string | base of the current program, hex |
| `iat` | string | table address, hex |
| `slots` | array | one object per non-null slot |

## Slot object

| field | type | meaning |
| --- | --- | --- |
| `index` | integer | zero-based slot number |
| `address` | string | slot address, hex |
| `pointer` | string | resolved pointer, hex |
| `symbol` | string | imported name, or `sub_<offset>` |
| `internal` | boolean | pointer falls inside the loaded image |

The array stops at the first null slot, matching the PE loader. A truncated
table therefore shows up as a missing suffix rather than as an error; compare
the slot count with the original file before trusting a diff.
