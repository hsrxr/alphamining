import requests
import json

cookies = {
    'cookieyes-consent': 'consentid:UzNWeU91NjlVcXRlWWJUZkgyRW9UV2l2dGlXM1BiaFo,consent:yes,action:yes,necessary:yes,functional:no,analytics:no,performance:no,advertisement:no,other:no',
    'AMP_MKTG_8f1ede8e9c': 'JTdCJTdE',
    't': 'eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJqdGkiOiJHMnpDNHZxWDZGd2pReHdNMElGNXY4TTV6d3QzVkNjMyIsImV4cCI6MTc3NjI1MTE0OX0.5PORIJF-vKG_wHbuNoJ4m8Nrb_195fL9YpadIbYg6sM',
    '_ga_FXKNEPLB1N': 'GS2.1.s1776236899$o1$g1$t1776237348$j60$l0$h0',
    'AMP_8f1ede8e9c': 'JTdCJTIyZGV2aWNlSWQlMjIlM0ElMjIzMDQ5ZTU0Zi0xYWQwLTQxMDItOTYzNC04M2VlMDZlZWM5MTMlMjIlMkMlMjJzZXNzaW9uSWQlMjIlM0ExNzc2MTUxMzUyMTg0JTJDJTIyb3B0T3V0JTIyJTNBZmFsc2UlN0Q=',
}

headers = {
    'accept': 'application/json;version=2.0',
    'accept-language': 'zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6,ko;q=0.5',
    'origin': 'https://platform.worldquantbrain.com',
    'priority': 'u=1, i',
    'referer': 'https://platform.worldquantbrain.com/',
    'sec-ch-ua': '"Chromium";v="146", "Not-A.Brand";v="24", "Microsoft Edge";v="146"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    'sec-fetch-dest': 'empty',
    'sec-fetch-mode': 'cors',
    'sec-fetch-site': 'same-site',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36 Edg/146.0.0.0',
    # 'cookie': 'cookieyes-consent=consentid:UzNWeU91NjlVcXRlWWJUZkgyRW9UV2l2dGlXM1BiaFo,consent:yes,action:yes,necessary:yes,functional:no,analytics:no,performance:no,advertisement:no,other:no; AMP_MKTG_8f1ede8e9c=JTdCJTdE; t=eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJqdGkiOiJHMnpDNHZxWDZGd2pReHdNMElGNXY4TTV6d3QzVkNjMyIsImV4cCI6MTc3NjI1MTE0OX0.5PORIJF-vKG_wHbuNoJ4m8Nrb_195fL9YpadIbYg6sM; _ga_FXKNEPLB1N=GS2.1.s1776236899$o1$g1$t1776237348$j60$l0$h0; AMP_8f1ede8e9c=JTdCJTIyZGV2aWNlSWQlMjIlM0ElMjIzMDQ5ZTU0Zi0xYWQwLTQxMDItOTYzNC04M2VlMDZlZWM5MTMlMjIlMkMlMjJzZXNzaW9uSWQlMjIlM0ExNzc2MTUxMzUyMTg0JTJDJTIyb3B0T3V0JTIyJTNBZmFsc2UlN0Q=',
}

response = requests.get('https://api.worldquantbrain.com/operators', cookies=cookies, headers=headers)
if response.status_code == 200:
    # 将抓取到的 JSON 数据保存到本地
    data = response.json()
    with open('wq_operators.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
    print("太棒了！数据已成功保存为 wq_operators.json")
else:
    
    # print(response.text)
    with open('wq_operators_error.html', 'w', encoding='utf-8') as f:
        f.write(response.text)
    print(f"请求失败，状态码: ")