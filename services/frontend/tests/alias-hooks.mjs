// Lets plain Node resolve the `#shared/...` alias Nuxt provides, so the pure
// helpers in `shared/utils` can be tested without building the app.
export async function resolve(specifier, context, nextResolve) {
	if (specifier.startsWith('#shared/')) {
		const target = new URL(`../shared/${specifier.slice('#shared/'.length)}.ts`, import.meta.url)
		return nextResolve(target.href, context)
	}
	// shared/ imports its siblings without an extension, as Nuxt allows
	const fromShared = context.parentURL?.includes('/shared/')
	if (fromShared && /^\.\.?\//.test(specifier) && !/\.[cm]?[jt]s$/.test(specifier)) {
		return nextResolve(`${specifier}.ts`, context)
	}
	return nextResolve(specifier, context)
}
