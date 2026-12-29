# Photos to be imported

Put pictures of people here. Name each file after the person:

| File name | Goes to |
|---|---|
| `Cal Stone.jpg` | the person of that name, if there is only one |
| `Ben Stone 1870.jpg` | the Ben Stone born in 1870 |
| `stone-ben-1870.jpg` | the person with that id (shown in grey on their page in the explorer) |
| `group Christmas 1950.jpg` | `family/media/groups/`, kept as it is |
| `place 14 Mill Lane.jpg` | `family/media/places/`, kept as it is |

Middle names can be left out. Any common picture format works. Then run, from the top of the repository:

```
python3 kin/tools/import_photos.py
python3 kin/explorer/tools/export_data.py
```

Each picture that matches one person is cropped to a square portrait, filed under
`family/media/people/<id>/` with the original beside it, and removed from this folder. A picture that
matches nobody, or more than one person, stays here and is listed with the people it could be.
