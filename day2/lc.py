from collections import defaultdict

class Solution:
    def topKFrequent(self, nums: list[int], k: int) -> list[int]:
        ans = defaultdict(int)
        for i in nums:
            ans[i] += 1

        temp = sorted(
            [(key, value) for key, value in ans.items()],
            key=lambda value: value[1],
            reverse=True,
        )

        return [item[0] for item in temp[:k]]


# time 30m, solved alone, not optmial tho. will try the bucket approach next.

from collections import Counter
class Solution:
    def topKFrequent(self, nums: list[int], k: int) -> list[int]:
        counts = Counter(nums)
        print(counts)
        buckets = [[] for _ in range(0,len(nums) + 1)]
        for nums,freq in counts.items():
            buckets[freq].append(nums)
        ans = []
        for  i in range(len(buckets)-1,0,-1):
            for num in buckets[i]:

                ans.append(num)
                if len(ans) ==k:
                    return ans
