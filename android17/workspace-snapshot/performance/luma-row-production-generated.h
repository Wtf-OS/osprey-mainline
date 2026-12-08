static void smoothLumaRow(uint8_t *destination, const uint8_t *original, const uint8_t *smooth, size_t width)
{
	size_t col = 0;
#if defined(__ARM_NEON)
	for (; col + 16 <= width; col += 16) {
		const uint8x16_t source = vld1q_u8(original + col);
		const uint8x16_t filtered = vld1q_u8(smooth + col);
		const uint8x16_t mask = vcleq_u8(vabdq_u8(source, filtered), vdupq_n_u8(8));
		vst1q_u8(destination + col, vbslq_u8(mask, filtered, source));
	}
#endif
	for (; col < width; ++col)
		destination[col] = std::abs(int(original[col]) - smooth[col]) <= 8 ? smooth[col] : original[col];
}
