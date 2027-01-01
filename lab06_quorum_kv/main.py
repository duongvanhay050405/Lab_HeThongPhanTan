"""Kho khoá-giá trị dựa trên quorum (luật bỏ phiếu Gifford): NR + NW > N và NW > N/2."""
import sys
from itertools import combinations
sys.stdout.reconfigure(encoding="utf-8")

def validate(n, nr, nw):
    """Trả về danh sách luật bị vi phạm (rỗng nghĩa là hợp lệ)."""
    errors = []
    if not (1 <= nr <= n and 1 <= nw <= n): errors.append("NR, NW phải nằm trong 1..N")
    if nr + nw <= n: errors.append(f"NR+NW={nr+nw} <= N={n} (đọc có thể không thấy bản mới)")
    if 2 * nw <= n: errors.append(f"NW={nw} <= N/2={n/2:g} (hai lần ghi có thể không giao nhau)")
    return errors

class Store:
    def __init__(self, n, nr, nw):
        self.n, self.nr, self.nw = n, nr, nw
        self.data = [{} for _ in range(n)]          # key -> (version, value)
        self.up = [True] * n

    def alive(self, order):
        return [i for i in order if self.up[i]]

    def write(self, key, value, order=None):
        order = self.alive(order if order is not None else range(self.n))
        if len(order) < self.nw:
            print(f"  GHI {key}={value}: TỪ CHỐI, còn {len(order)} bản sao < NW={self.nw}")
            return False
        group = order[:self.nw]
        # Cộng phiên bản từ nhóm ghi; NW > N/2 bảo đảm nhóm này thấy lần ghi trước
        version = 1 + max(self.data[i].get(key, (0, None))[0] for i in group)
        for i in group: self.data[i][key] = (version, value)
        print(f"  GHI {key}={value} v{version} vào {[f'S{i+1}' for i in group]}")
        return True

    def read(self, key, order=None):
        order = self.alive(order if order is not None else range(self.n))
        if len(order) < self.nr:
            print(f"  ĐỌC {key}: TỪ CHỐI, còn {len(order)} bản sao < NR={self.nr}")
            return None
        group = order[:self.nr]
        version, value = max((self.data[i].get(key, (0, None)) for i in group), key=lambda x: x[0])
        print(f"  ĐỌC {key} từ {[f'S{i+1}' for i in group]} -> {value} (v{version})")
        return value

def always_fresh(n, nr, nw):
    """Vét cạn: mọi nhóm đọc có giao với mọi nhóm ghi không."""
    return all(set(r) & set(w) for r in combinations(range(n), nr) for w in combinations(range(n), nw))

def scenario(title, n, nr, nw):
    print(f"\n=== {title}: N={n}, NR={nr}, NW={nw} ===")
    assert not validate(n, nr, nw) and always_fresh(n, nr, nw)
    s = Store(n, nr, nw)
    back = list(range(n))[::-1]                      # đọc từ đầu bên kia: trường hợp xấu nhất
    s.write("diem", 7)
    s.write("diem", 9)
    assert s.read("diem", back) == 9
    print(f"  Chịu lỗi: ghi được khi chết tối đa {n-nw} node, đọc được khi chết tối đa {n-nr} node")
    return s

def main():
    print("=== Kiểm tra cấu hình (N=5) ===")
    for nr, nw in [(1, 5), (3, 3), (2, 4), (2, 3), (4, 2)]:
        errors = validate(5, nr, nw)
        print(f"NR={nr} NW={nw}: " + ("HỢP LỆ" if not errors else "KHÔNG HỢP LỆ - " + "; ".join(errors)))

    scenario("Đọc nhiều (ROWA)", 5, 1, 5)
    scenario("Ghi nhiều (NW nhỏ nhất)", 5, 3, 3)
    s = scenario("Cân bằng", 5, 2, 4)

    print("\n=== Lỗi node với N=5, NR=2, NW=4 ===")
    s.up[0] = False
    assert s.write("diem", 10)
    assert s.read("diem") == 10
    s.up[1] = False
    assert not s.write("diem", 8)
    assert s.read("diem", [4, 3, 2]) == 10
    print("  Đọc vẫn đúng, ghi bị chặn: PASS")

    print("\n=== Đối chứng: cấu hình sai N=5, NR=2, NW=3 ===")
    bad = Store(5, 2, 3)
    bad.write("diem", 9)
    assert bad.read("diem", [4, 3]) is None and not always_fresh(5, 2, 3)
    print("  Đọc cũ vì nhóm đọc không giao nhóm ghi: đã tái hiện")

if __name__ == "__main__":
    main()
