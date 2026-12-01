import urllib.request
import os
import json

screens = [
    {"id": "689e659286c245539a7201021cf4aeed", "title": "Application_Details_Overview", "url": "https://contribution.usercontent.google.com/download?c=CgthaWRhX2NvZGVmeBJ7Eh1hcHBfY29tcGFuaW9uX2dlbmVyYXRlZF9maWxlcxpaCiVodG1sXzAwMDY1NzZlMTE0ZDNlZjcwNDMxMTcwMzEyMzkyM2NiEgsSBxDAqZymoRQYAZIBIwoKcHJvamVjdF9pZBIVQhMyMzg3ODI0NzY0NTIyMDMyNTkx&filename=&opi=89354086"},
    {"id": "43a587051d464901b38d0e3e779b8e28", "title": "Shader", "url": "https://contribution.usercontent.google.com/download?c=CgthaWRhX2NvZGVmeBJ7Eh1hcHBfY29tcGFuaW9uX2dlbmVyYXRlZF9maWxlcxpaCiVodG1sXzExODJjMmRkMGI3NTRmYTZiZDI0MGE3YWVmNDY1OGFlEgsSBxDAqZymoRQYAZIBIwoKcHJvamVjdF9pZBIVQhMyMzg3ODI0NzY0NTIyMDMyNTkx&filename=&opi=89354086"},
    {"id": "17d1d49c8cd94e10b60dea1f40c52998", "title": "Dashboard", "url": "https://contribution.usercontent.google.com/download?c=CgthaWRhX2NvZGVmeBJ7Eh1hcHBfY29tcGFuaW9uX2dlbmVyYXRlZF9maWxlcxpaCiVodG1sXzAwMDY1NzZlMTE2YTRhNTYwNzc5ODRjMGFiMjZlNDI3EgsSBxDAqZymoRQYAZIBIwoKcHJvamVjdF9pZBIVQhMyMzg3ODI0NzY0NTIyMDMyNTkx&filename=&opi=89354086"},
    {"id": "2b5e79260f16461ea4e624077579aed8", "title": "New_Deployment", "url": "https://contribution.usercontent.google.com/download?c=CgthaWRhX2NvZGVmeBJ7Eh1hcHBfY29tcGFuaW9uX2dlbmVyYXRlZF9maWxlcxpaCiVodG1sXzAwMDY1NzZlMTIxMWU0OWYwMmQzYzA1ZjljMThiYTgyEgsSBxDAqZymoRQYAZIBIwoKcHJvamVjdF9pZBIVQhMyMzg3ODI0NzY0NTIyMDMyNTkx&filename=&opi=89354086"},
    {"id": "53bc888e85ce418bbc3cbb59eaa2bfd8", "title": "Login", "url": "https://contribution.usercontent.google.com/download?c=CgthaWRhX2NvZGVmeBJ7Eh1hcHBfY29tcGFuaW9uX2dlbmVyYXRlZF9maWxlcxpaCiVodG1sXzAwMDY1NzZlMTBkODI0ZTcwMWE2MzJiNWY4Mzk2YmI5EgsSBxDAqZymoRQYAZIBIwoKcHJvamVjdF9pZBIVQhMyMzg3ODI0NzY0NTIyMDMyNTkx&filename=&opi=89354086"},
    {"id": "4c5257129ba44ea39b294b38aeab89c3", "title": "Applications_Empty_State", "url": "https://contribution.usercontent.google.com/download?c=CgthaWRhX2NvZGVmeBJ7Eh1hcHBfY29tcGFuaW9uX2dlbmVyYXRlZF9maWxlcxpaCiVodG1sXzAwMDY1NzZlMTE1YTkzYmEwOTM0ZDZiZGQzMTgyMmIyEgsSBxDAqZymoRQYAZIBIwoKcHJvamVjdF9pZBIVQhMyMzg3ODI0NzY0NTIyMDMyNTkx&filename=&opi=89354086"},
    {"id": "650311de62a04b63b9ba403041a94a94", "title": "Application_Details_Repository", "url": "https://contribution.usercontent.google.com/download?c=CgthaWRhX2NvZGVmeBJ7Eh1hcHBfY29tcGFuaW9uX2dlbmVyYXRlZF9maWxlcxpaCiVodG1sXzAwMDY1NzZlMTIxZTYyYjQwODlhZjZjMWYxMmIzMDI3EgsSBxDAqZymoRQYAZIBIwoKcHJvamVjdF9pZBIVQhMyMzg3ODI0NzY0NTIyMDMyNTkx&filename=&opi=89354086"},
    {"id": "4cedc93f7e4346ed8509bd7f2d0071e6", "title": "Applications", "url": "https://contribution.usercontent.google.com/download?c=CgthaWRhX2NvZGVmeBJ7Eh1hcHBfY29tcGFuaW9uX2dlbmVyYXRlZF9maWxlcxpaCiVodG1sXzAwMDY1NzZlMTFhOGFhY2EwMDMwMzE0MjFkMWY2ZTE5EgsSBxDAqZymoRQYAZIBIwoKcHJvamVjdF9pZBIVQhMyMzg3ODI0NzY0NTIyMDMyNTkx&filename=&opi=89354086"},
    {"id": "95ed0f2b775f4f5cb5b6495ed26084cc", "title": "Infrastructure", "url": "https://contribution.usercontent.google.com/download?c=CgthaWRhX2NvZGVmeBJ7Eh1hcHBfY29tcGFuaW9uX2dlbmVyYXRlZF9maWxlcxpaCiVodG1sXzAwMDY1NzZlMTEwMGE1MDAwMDMwMzE0MjFkMWY2ZTE5EgsSBxDAqZymoRQYAZIBIwoKcHJvamVjdF9pZBIVQhMyMzg3ODI0NzY0NTIyMDMyNTkx&filename=&opi=89354086"},
    {"id": "acf9a90aac2e4c9cade3fb03240637d0", "title": "Infrastructure_Platform", "url": "https://contribution.usercontent.google.com/download?c=CgthaWRhX2NvZGVmeBJ7Eh1hcHBfY29tcGFuaW9uX2dlbmVyYXRlZF9maWxlcxpaCiVodG1sXzhmYTQ1ZTFkNTRhMTQ5YmM4MjRjYzYyMjhlNjFkYjUzEgsSBxDAqZymoRQYAZIBIwoKcHJvamVjdF9pZBIVQhMyMzg3ODI0NzY0NTIyMDMyNTkx&filename=&opi=89354086"},
    {"id": "bb799aee89bb4adfa49811c0dddb15ca", "title": "Settings", "url": "https://contribution.usercontent.google.com/download?c=CgthaWRhX2NvZGVmeBJ7Eh1hcHBfY29tcGFuaW9uX2dlbmVyYXRlZF9maWxlcxpaCiVodG1sXzAwMDY1NzZlMTBmMGVhZDgwNzc5OWY3YTU3MmM5Y2IwEgsSBxDAqZymoRQYAZIBIwoKcHJvamVjdF9pZBIVQhMyMzg3ODI0NzY0NTIyMDMyNTkx&filename=&opi=89354086"},
    {"id": "d679af2bb124412c942e436742a87289", "title": "Landing_Page", "url": "https://contribution.usercontent.google.com/download?c=CgthaWRhX2NvZGVmeBJ7Eh1hcHBfY29tcGFuaW9uX2dlbmVyYXRlZF9maWxlcxpaCiVodG1sXzAwMDY1NzZlMTBlM2JjODkwOTI1ZDQwZTI0Mzg4NGNkEgsSBxDAqZymoRQYAZIBIwoKcHJvamVjdF9pZBIVQhMyMzg3ODI0NzY0NTIyMDMyNTkx&filename=&opi=89354086"},
    {"id": "f6f67743afcf4edfae081868e46e98da", "title": "Monitoring", "url": "https://contribution.usercontent.google.com/download?c=CgthaWRhX2NvZGVmeBJ7Eh1hcHBfY29tcGFuaW9uX2dlbmVyYXRlZF9maWxlcxpaCiVodG1sXzljM2ExMmFiN2RiMjQ0MzQ4ZGViYWMzNDUyZWVkMDdlEgsSBxDAqZymoRQYAZIBIwoKcHJvamVjdF9pZBIVQhMyMzg3ODI0NzY0NTIyMDMyNTkx&filename=&opi=89354086"},
    {"id": "67fd37bbe28c4c05a0d4285e020c75b9", "title": "Deployment_Progress", "url": "https://contribution.usercontent.google.com/download?c=CgthaWRhX2NvZGVmeBJ7Eh1hcHBfY29tcGFuaW9uX2dlbmVyYXRlZF9maWxlcxpaCiVodG1sXzVmOTY3Yjg1YzVhYjQ3ZDM4ZDhjYzA5MjI0ZjFmNzAwEgsSBxDAqZymoRQYAZIBIwoKcHJvamVjdF9pZBIVQhMyMzg3ODI0NzY0NTIyMDMyNTkx&filename=&opi=89354086"},
    {"id": "88cf9c54ef254d53980c0afcdbb5d494", "title": "Infrastructure_Platform_Variant", "url": "https://contribution.usercontent.google.com/download?c=CgthaWRhX2NvZGVmeBJ7Eh1hcHBfY29tcGFuaW9uX2dlbmVyYXRlZF9maWxlcxpaCiVodG1sX2E1OTg3ZmI2OGMzOTRlYWY5NmQ4MDZmNzJkMWI1ZWMwEgsSBxDAqZymoRQYAZIBIwoKcHJvamVjdF9pZBIVQhMyMzg3ODI0NzY0NTIyMDMyNTkx&filename=&opi=89354086"},
    {"id": "917bbcb353944340876de5b774ba1be0", "title": "Application_Details_Logs", "url": "https://contribution.usercontent.google.com/download?c=CgthaWRhX2NvZGVmeBJ7Eh1hcHBfY29tcGFuaW9uX2dlbmVyYXRlZF9maWxlcxpaCiVodG1sXzAwMDY1NzZlMTE3YjY0NDgwMmE5ODhmYjdiMGRiZTc2EgsSBxDAqZymoRQYAZIBIwoKcHJvamVjdF9pZBIVQhMyMzg3ODI0NzY0NTIyMDMyNTkx&filename=&opi=89354086"},
    {"id": "96ee6b7c4e694919a4fe5dfa02172b7b", "title": "Deployments_List", "url": "https://contribution.usercontent.google.com/download?c=CgthaWRhX2NvZGVmeBJ7Eh1hcHBfY29tcGFuaW9uX2dlbmVyYXRlZF9maWxlcxpaCiVodG1sXzBjNDI3ODYyMzc1MTQ2ZTA5NmRhNDQ0MDM4NzUwNzZiEgsSBxDAqZymoRQYAZIBIwoKcHJvamVjdF9pZBIVQhMyMzg3ODI0NzY0NTIyMDMyNTkx&filename=&opi=89354086"},
    {"id": "a659e95ed1054f6c8a7ac4b317d9ce64", "title": "Dashboard_Enhanced", "url": "https://contribution.usercontent.google.com/download?c=CgthaWRhX2NvZGVmeBJ7Eh1hcHBfY29tcGFuaW9uX2dlbmVyYXRlZF9maWxlcxpaCiVodG1sXzI2MzViNTg3MmY2ZTRkMzM4NTdmOTJjYjE2YWNmMDAwEgsSBxDAqZymoRQYAZIBIwoKcHJvamVjdF9pZBIVQhMyMzg3ODI0NzY0NTIyMDMyNTkx&filename=&opi=89354086"}
]

out_dir = os.path.join("frontend", "downloaded_screens")
os.makedirs(out_dir, exist_ok=True)

for s in screens:
    filename = f"{s['title']}_{s['id']}.html"
    filepath = os.path.join(out_dir, filename)
    print(f"Downloading {s['title']} ({s['id']})...")
    try:
        urllib.request.urlretrieve(s['url'], filepath)
        print(f"Saved to {filepath}")
    except Exception as e:
        print(f"Failed to download {s['title']}: {e}")

print("Done downloading all screens.")
