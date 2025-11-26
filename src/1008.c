// test_08_comprehensive.c
const int BASE = 10;
int v0 = 5;

int main() {
    const int OFFSET = 2;
    int input;
    input = getint(); // 输入 8

    // 复杂计算:
    // term1 = 8 + 5 = 13
    int term1 = input + v0;

    {
        int v0 = 0; // 覆盖全局 v0
        // term2 = (13 * 10) / (2 + 0) = 130 / 2 = 65
        int term2 = term1 * BASE / (OFFSET + v0);
        printf("Inner term2: %d\n", term2);

        int neg = -term2; // -65
        printf("Inner neg: %d\n", neg);
    }

    // 外部 v0 还是 5
    // res = 13 % 5 = 3
    int res = term1 % v0;

    printf("Final: %d", res);
    return 0;
}