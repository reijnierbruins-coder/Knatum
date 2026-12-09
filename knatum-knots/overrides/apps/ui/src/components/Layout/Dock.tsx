import {Tabs, TabsList, TabsTrigger} from '@/components/ui/tabs'
import {NavLink, useLocation} from 'react-router-dom'
import {motion} from 'framer-motion'
import HomeIcon from '@/assets/home.svg?react'
import InsightsIcon from '@/assets/insights.svg?react'
import SettingsIcon from '@/assets/settings.svg?react'
import {GradientBorderFromTop} from '@/components/shared/GradientBorders'
import {cn} from '@/lib/utils'

export default function Dock({className}: {className?: string}) {
	const {pathname} = useLocation()
	const activeTab =
		pathname === '/'
			? '/'
			: pathname === '/insights'
				? 'insights'
				: pathname === '/settings'
					? 'settings'
					: 'none'

	return (
		<Tabs value={activeTab} className={cn('w-max max-w-[calc(100vw-1rem)]', className)}>
			<div data-knatum-dock-outline='true' className='relative flex max-w-[calc(100vw-1rem)] flex-nowrap items-center overflow-x-auto rounded-full bg-dock-gradient py-0 px-1.5 backdrop-blur-2xl ring-1 ring-white/6 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden'>
				<GradientBorderFromTop />
				<TabsList className='inline-flex h-auto w-auto shrink-0 items-center justify-center gap-0 bg-transparent p-0'>
					<DockTrigger value='/' to='/' Icon={HomeIcon} label='Home' active={activeTab === '/'} />
					<DockTrigger value='insights' to='/insights' Icon={InsightsIcon} label='Insights' active={activeTab === 'insights'} />
					<DockTrigger value='settings' to='/settings' Icon={SettingsIcon} label='Settings' active={activeTab === 'settings'} />
				</TabsList>
				<DockExternalLink href='/wallet#datum' image='/knatum-assets/logos/datum.jpg' label='Datum' />
				<DockExternalLink href='/wallet#wallet-generator' image='/knatum-assets/logos/wallet-generator.webp' label='Wallet Generator' />
				<DockExternalLink href='/wallet#watch' image='/knatum-assets/logos/watch-only.webp' label='Wallet' />
				<DockExternalLink href='/wallet#signer' image='/knatum-assets/logos/offline-signer.webp' label='Signer' />
			</div>
		</Tabs>
	)
}

function DockTrigger({value, to, Icon, label, active}: {
	value: string
	to: string
	Icon: React.FC<React.SVGProps<SVGSVGElement>>
	label: string
	active: boolean
}) {
	return (
		<TabsTrigger value={value} asChild className='shrink-0 cursor-pointer rounded-full py-2.5 px-2 data-[state=active]:bg-transparent transition-colors'>
			<NavLink to={to} className='group relative inline-flex items-center gap-1 rounded-full text-white/60 transition-colors data-[state=active]:text-white data-[state=active]:delay-[200ms]'>
				{active && (
					<motion.span layoutId='dock-pill' className='absolute inset-0 -z-10 rounded-full bg-[#252525]' transition={{type: 'tween', ease: 'easeInOut', duration: 0.2}}>
						<GradientBorderFromTop />
					</motion.span>
				)}
				<motion.div layout initial={false} animate={active ? 'show' : 'hide'} variants={{show: {width: 18, opacity: 1, marginRight: 0}, hide: {width: 0, opacity: 0, marginRight: 0}}} transition={{duration: 0.15}} className='overflow-hidden flex-shrink-0'>
					{active && <Icon className='h-[18px] w-[18px]' />}
				</motion.div>
				<span className='text-[12px] font-[400]'>{label}</span>
			</NavLink>
		</TabsTrigger>
	)
}

function DockExternalLink({href, image, label}: {href: string; image: string; label: string}) {
	return (
		<a href={href} aria-label={label} className='group relative inline-flex shrink-0 items-center gap-1 rounded-full px-2 py-2.5 text-white/60 transition-colors hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white/60'>
			<img src={image} alt='' aria-hidden='true' width={18} height={18} loading='eager' className='h-[18px] w-[18px] flex-shrink-0 rounded-sm object-contain' />
			<span className='text-[12px] font-[400]'>{label}</span>
		</a>
	)
}
